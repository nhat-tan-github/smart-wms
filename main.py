# -*- coding: utf-8 -*-
"""
Giao dien CLI WMS - chay: python main.py (thu muc smart-wms).
Python 3.8+.
"""

from __future__ import annotations

import os
import sys
from typing import Any, Dict

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.warehouse import Warehouse
from core.scheduler import Task


def _print_header(title: str) -> None:
    print("\n" + "=" * 49)
    print("  " + title)
    print("=" * 49)


def _format_items_vi(items: Dict[str, Any]) -> str:
    parts = []
    for pid in sorted(items.keys()):
        parts.append("{0} x{1}".format(pid, items[pid]))
    return ", ".join(parts) if parts else "(khong co)"


def _print_truck_peek(w: Warehouse) -> bool:
    t = w.get_next_truck()
    if not t:
        print("\n[Hien tai khong co xe nao trong hang doi.]")
        return False
    truck_id, cap = t
    print("\n[Thong tin xe tiep theo - FIFO]")
    print("  Ma xe             :", truck_id)
    print("  Tai trong toi da  :", cap, "kg")
    print("  Don hang cho xu ly:", ", ".join(w.pending_orders) if w.pending_orders else "(trong)")
    return True


def _print_dispatch_preview(res: dict) -> None:
    cap = res.get("capacity")

    _print_header("[STEP 1] Xe vao dock - Lay xe dau tien trong hang doi (FIFO)")
    print("  - Ma xe             :", res.get("truck_id"))
    print("  - Tai trong toi da  :", cap, "kg")

    _print_header("[STEP 2] Danh sach don hang dang cho xu ly")
    print(
        "  Day la cac don hang chua co xe nao nhan. He thong se chon ra to hop toi uu.",
    )
    pool = res.get("order_knapsack_pool", [])
    print(
        "\n  {0:<4} {1:<10} {2:>16} {3:>18}".format(
            "STT", "Ma don", "Tong khoi luong (kg)", "Tong gia tri (USD)",
        ),
    )
    print("  " + "-" * 46)
    for i, row in enumerate(pool, start=1):
        print(
            "  {0:<4} {1:<10} {2:>16.3f} {3:>18.2f}".format(
                i,
                row.get("order_id"),
                float(row.get("weight_kg", 0)),
                float(row.get("value_usd", 0)),
            ),
        )

    _print_header("[STEP 3] Chon don hang toi uu cho xe (Knapsack - khong chia nho don)")
    print(
        "  Xe chi cho duoc toi da {0} kg. He thong chon cac don hang nguyen ven "
        "(khong xe le) de dat tong gia tri cao nhat.".format(cap),
    )
    ids = res.get("selected_order_ids", [])
    print("  - Cac don duoc chon   :", ", ".join(ids) if ids else "(khong co)")
    print(
        "  - Tong khoi luong     :",
        res.get("order_pick_total_weight_kg"),
        "kg",
    )
    print(
        "  - Tong gia tri        :",
        res.get("order_pick_total_value_usd"),
        "USD",
    )
    print(
        "  - Gia tri toi uu (DP):",
        res.get("knapsack_orders_dp_value_usd"),
        "USD",
    )

    _print_header("[STEP 4] Xac dinh vi tri hang trong kho (AVL Tree)")
    print(
        "  Tu cac don da chon, he thong gop danh sach san pham chi tiet, sau do "
        "tra cuu so do kho de biet moi san pham nam o o ke nao va kiem tra ton kho.",
    )
    print("  - San pham can lay (product_id, so luong):")
    for pair in res.get("merged_order_lines", []):
        print("      ", pair[0], "x", pair[1])
    print("  - Chieu cao cay AVL   :", res.get("avl_height"))
    print("  - Tong don vi can lay:", res.get("units_total"))
    print("  - Kiem tra ton kho    : Du ton kho de thuc hien don da chon.")

    _print_header("[STEP 5] Phan cong robot lay hang tai cac o ke (Greedy + Gantt)")
    print(
        "  Moi o ke can den la mot nhiem vu. Robot nao dang ranh va du suc nang "
        "se nhan nhiem vu tiep theo. Cac robot hoat dong song song de toi uu thoi gian.",
    )
    print("\n  [Gantt tong quan - tat ca robot]")
    print(res.get("gantt_all", ""))

    plan = res.get("robot_plan", {})
    for rid, pack in sorted(plan.items()):
        tasks = pack.get("tasks", [])
        n = len(tasks)
        print("\n  [{0}] nhan {1} nhiem vu:".format(rid, n))
        for t in tasks:
            assert isinstance(t, Task)
            hang = _format_items_vi(t.items)
            print(
                "      - Den bin {0} lay hang: {1} - thoi gian {2}->{3}".format(
                    t.bin_id,
                    hang,
                    t.start_time,
                    t.end_time,
                ),
            )
        print("  ", pack.get("gantt", ""))

    _print_header("Tom tat thay doi ton kho (du kien)")
    for pid, delta in res.get("stock_delta", {}).items():
        print("  ", pid, ":", delta)


def menu_option1(w: Warehouse) -> None:
    if not _print_truck_peek(w):
        return
    a = input("\nBat dau xu ly? (y/n): ").strip().lower()
    if a != "y":
        print("Da huy, quay lai menu.")
        return

    res = w.process_truck(confirm=False)
    if not res.get("ok"):
        print("\n[Loi]", res.get("error"))
        return

    _print_dispatch_preview(res)

    b = input("\nXac nhan xuat hang? (y/n): ").strip().lower()
    if b == "y":
        out = w.process_truck(confirm=True)
        if out.get("committed"):
            print("\n[OK] Xuat hang thanh cong. Da ghi transaction_log.json")
            print(
                "  Don da xoa khoi danh sach cho:",
                ", ".join(out.get("selected_order_ids", [])),
            )
        else:
            print("\n[Loi]", out.get("error"))
    else:
        w.cancel_pending_dispatch()
        print(
            "\nDa huy xuat hang - khong cap nhat ton kho, xe khong quay lai bai.",
        )


def menu_option2(w: Warehouse) -> None:
    _print_header("Hang doi xe cho vao dock (FIFO Queue)")
    rows = w.queue.view_all()
    if not rows:
        print("  (Trong)")
        return
    print("  {0:<4} {1:<14} {2:<14}".format("STT", "Ma xe", "Tai trong (kg)"))
    print("  " + "-" * 34)
    for i, (tid, cap) in enumerate(rows, start=1):
        print("  {0:<4} {1:<14} {2:<14}".format(i, tid, cap))
    print(
        "\n  Don hang dang cho xu ly:",
        ", ".join(w.pending_orders) if w.pending_orders else "(trong)",
    )


def menu_option3(w: Warehouse) -> None:
    print(w.get_avl_visualization())
    while True:
        pid = input("\nNhap ma san pham (product_id) de tra cuu (Enter de thoat): ").strip()
        if not pid:
            break
        hit = w.search_product_in_avl(pid)
        if hit:
            bid, data = hit
            print("  Tim thay - ma o ke (bin):", bid)
            print("  Ten hang:", data.get("name"))
            print("  Ton kho :", data.get("qty"))
        else:
            print("  Khong tim thay san pham:", pid)


def menu_option4(w: Warehouse) -> None:
    rep = w.get_fefo_report()
    _print_header("Bao cao ton kho & Han su dung (FEFO)")
    for row in rep["sorted_items"]:
        exp = str(row[5])
        warn = ""
        if row in rep["expiring_soon"]:
            warn += " [SAP HET HAN]"
        if row in rep["low_stock"]:
            warn += " [TON THAP]"
        print(
            " ",
            row[1],
            row[2],
            "| han:",
            exp,
            "| ton:",
            row[6],
            warn,
        )
    print("\n  Tong gia tri ton kho (USD):", round(rep["total_value"], 2))


def menu_option5() -> None:
    from benchmark import run_benchmark

    run_benchmark()


def main() -> None:
    w = Warehouse()
    while True:
        print("\n" + "=" * 49)
        print("   HE THONG QUAN LY KHO THONG MINH - WMS")
        print("=" * 49)
        print("1. Dieu phoi xe - Chon don hang & Xuat kho tu dong")
        print("2. Xem hang doi xe cho vao dock (FIFO Queue)")
        print("3. Xem so do kho & Tra cuu vi tri hang (AVL Tree)")
        print("4. Bao cao ton kho & Han su dung (FEFO)")
        print("5. So sanh hieu nang thuat toan (Benchmark)")
        print("0. Thoat")
        print("=" * 49)
        choice = input("Chon: ").strip()
        if choice == "1":
            menu_option1(w)
        elif choice == "2":
            menu_option2(w)
        elif choice == "3":
            menu_option3(w)
        elif choice == "4":
            menu_option4(w)
        elif choice == "5":
            menu_option5()
        elif choice == "0":
            print("Tam biet.")
            break
        else:
            print("Lua chon khong hop le.")


if __name__ == "__main__":
    main()
