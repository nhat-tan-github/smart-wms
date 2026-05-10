# -*- coding: utf-8 -*-
"""
Giao dien CLI WMS — chay: python main.py (thu muc smart-wms).
Python 3.8+.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.warehouse import Warehouse
from core.scheduler import Task


def _print_header(title: str) -> None:
    print("\n" + "=" * 50)
    print("  " + title)
    print("=" * 50)


def _print_truck_peek(w: Warehouse) -> bool:
    t = w.get_next_truck()
    if not t:
        print("\n[Hien tai khong co xe nao trong hang doi.]")
        return False
    truck_id, cap = t
    print("\n[Xe tiep theo FIFO]")
    print("  Ma xe        :", truck_id)
    print("  Tai trong    :", cap, "kg")
    print("  (Don hang se duoc he thong tu chon tu pool PENDING_ORDERS)")
    pend = w.pending_orders
    print("  Pool don cho :", ", ".join(pend) if pend else "(trong)")
    return True


def _print_dispatch_preview(res: dict) -> None:
    _print_header("[STEP 1] Hang doi FIFO - xe vao dock")
    print("  Xe:", res.get("truck_id"), "| Tai trong toi da:", res.get("capacity"), "kg")

    _print_header("[STEP 2] Pool don hang cho (PENDING) & ung vien Knapsack")
    pool = res.get("order_knapsack_pool", [])
    for row in pool:
        print(
            "   ",
            row.get("order_id"),
            "| tong khoi luong:",
            row.get("weight_kg"),
            "kg | tong gia tri:",
            row.get("value_usd"),
            "USD",
        )

    _print_header("[STEP 3] Knapsack 0/1 - chon tap don (khong chia nho)")
    print("  Tai trong xe:", res.get("capacity"), "kg")
    print("  Gia tri toi uu (DP tren tap don, USD):", res.get("knapsack_orders_dp_value_usd"))
    ids = res.get("selected_order_ids", [])
    print("  Cac don hang duoc chon cho xe nay:", ", ".join(ids) if ids else "(khong co)")
    print(
        "  Tong khoi luong hang da chon:",
        res.get("order_pick_total_weight_kg"),
        "kg | Tong gia tri:",
        res.get("order_pick_total_value_usd"),
        "USD",
    )

    _print_header("[STEP 4] Gop chi tiet san pham + tim bin (AVL)")
    print("  Dong hang sau khi gop (product_id, qty):")
    for pair in res.get("merged_order_lines", []):
        print("   ", pair)
    print("  Tong don vi can lay:", res.get("units_total"))
    print("  Chieu cao cay AVL:", res.get("avl_height"))

    _print_header("[STEP 5] Lap lich robot (duration giam dan, robot ranh + suc nang) + Gantt")
    plan = res.get("robot_plan", {})
    print(res.get("gantt_all", ""))
    for rid, pack in sorted(plan.items()):
        tasks = pack.get("tasks", [])
        print("\n  [{0}] so task: {1}".format(rid, len(tasks)))
        for t in tasks:
            assert isinstance(t, Task)
            print(
                "    -",
                t.task_id,
                "robot",
                t.assigned_robot,
                "bin",
                t.bin_id,
                "dur",
                t.duration,
                "load_kg",
                round(t.load_kg, 3),
                "time",
                t.start_time,
                "-",
                t.end_time,
                "items",
                t.items,
            )
        print("  Gantt:", pack.get("gantt", ""))

    _print_header("Tom tat thay doi ton kho (du kien)")
    for pid, delta in res.get("stock_delta", {}).items():
        print(" ", pid, ":", delta)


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
            print("  Don da xoa khoi PENDING:", ", ".join(out.get("selected_order_ids", [])))
        else:
            print("\n[Loi]", out.get("error"))
    else:
        w.cancel_pending_dispatch()
        print("\nDa huy xuat hang - khong cap nhat ton kho, xe khong quay lai bai.")


def menu_option2(w: Warehouse) -> None:
    _print_header("Danh sach xe trong bai (FIFO)")
    rows = w.queue.view_all()
    if not rows:
        print("(Trong)")
        return
    print("{0:4} {1:14} {2:12}".format("STT", "Ma xe", "Tai trong (kg)"))
    for i, (tid, cap) in enumerate(rows, start=1):
        print("{0:4} {1:14} {2:10}".format(i, tid, cap))
    print("\nPool don PENDING:", ", ".join(w.pending_orders) if w.pending_orders else "(trong)")


def menu_option3(w: Warehouse) -> None:
    print(w.get_avl_visualization())
    while True:
        pid = input("\nNhap product_id tim kiem (Enter de thoat): ").strip()
        if not pid:
            break
        hit = w.search_product_in_avl(pid)
        if hit:
            bid, data = hit
            print("  Tim thay - bin:", bid)
            print("  Ten:", data.get("name"))
            print("  Ton:", data.get("qty"))
        else:
            print("  Khong tim thay san pham:", pid)


def menu_option4(w: Warehouse) -> None:
    rep = w.get_fefo_report()
    _print_header("Bao cao FEFO (sap xep theo han dung)")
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
    print("\nTong gia tri ton kho (USD):", round(rep["total_value"], 2))


def menu_option5() -> None:
    from benchmark import run_benchmark

    run_benchmark()


def main() -> None:
    w = Warehouse()
    while True:
        print("\n" + "=" * 49)
        print("   HE THONG QUAN LY KHO THONG MINH - WMS")
        print("=" * 49)
        print("1. Dieu phoi xe tu bai vao dock (FIFO) & xu ly don hang")
        print("2. Xem danh sach xe dang cho trong bai")
        print("3. Xem ban do kho (AVL Tree + tim san pham)")
        print("4. Bao cao ton kho & FEFO")
        print("5. Benchmark hieu suat thuat toan")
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
