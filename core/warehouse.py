# -*- coding: utf-8 -*-
"""Dieu phoi trung tam WMS — queue, AVL, Knapsack theo DON, robot, pending orders."""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from .avl_tree import AVLTree
from .knapsack import knapsack_01
from .queue_manager import TruckQueue
from .scheduler import Task, assign_to_robots, compute_task_duration, format_multi_robot_gantt
from . import sorter

InventoryRow = List[Any]


def _log_path() -> str:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "transaction_log.json")


def merge_order_lines(
    order_ids: List[str],
    orders_dict: Dict[str, List[Tuple[str, int]]],
) -> List[Tuple[str, int]]:
    acc: Dict[str, int] = {}
    for oid in order_ids:
        for pid, qty in orders_dict.get(oid, []):
            acc[pid] = acc.get(pid, 0) + int(qty)
    return sorted(acc.items(), key=lambda x: x[0])


class DispatchCoordinator:
    """Phan bo don vi tu dong hang; Knapsack cap don; task + robot."""

    def __init__(self, avl: AVLTree) -> None:
        self._avl = avl

    def allocate_order_to_units(
        self, order_lines: List[Tuple[str, int]]
    ) -> Tuple[List[Tuple[float, float, str, int]], Optional[str]]:
        units: List[Tuple[float, float, str, int]] = []
        for product_id, need in order_lines:
            need_left = need
            bins = self._avl.search_all_bins_with_product(product_id)
            bins.sort(key=lambda x: x[0])
            for bin_id, pdata in bins:
                if need_left <= 0:
                    break
                qty = int(pdata["qty"])
                if qty <= 0:
                    continue
                take = min(qty, need_left)
                w = float(pdata["weight"])
                v = float(pdata["value"])
                for _ in range(take):
                    units.append((w, v, product_id, bin_id))
                need_left -= take
            if need_left > 0:
                msg = "Thieu hang: product_id={0}, thieu {1} don vi".format(
                    product_id, need_left,
                )
                return [], msg
        return units, None

    def order_weight_value(
        self, lines: List[Tuple[str, int]],
    ) -> Tuple[float, float, Optional[str]]:
        units, err = self.allocate_order_to_units(lines)
        if err:
            return 0.0, 0.0, err
        tw = sum(u[0] for u in units)
        tv = sum(u[1] for u in units)
        return tw, tv, None

    @staticmethod
    def units_to_per_bin_all(
        units: List[Tuple[float, float, str, int]],
    ) -> Dict[int, Dict[str, int]]:
        per_bin: Dict[int, Dict[str, int]] = {}
        for _w, _v, p, bin_id in units:
            per_bin.setdefault(bin_id, {})
            per_bin[bin_id][p] = per_bin[bin_id].get(p, 0) + 1
        return per_bin

    @staticmethod
    def build_tasks(
        per_bin: Dict[int, Dict[str, int]],
        units: List[Tuple[float, float, str, int]],
    ) -> List[Task]:
        """Moi task = 1 bin; load_kg = tong khoi luong lay; duration = dock->bin + lay (2-4)."""
        tasks: List[Task] = []
        for idx, bin_id in enumerate(sorted(per_bin.keys())):
            load = sum(u[0] for u in units if u[3] == bin_id)
            dur = compute_task_duration(bin_id)
            tid = "T-{0}-{1}".format(bin_id, idx)
            tasks.append(
                Task(
                    tid,
                    bin_id,
                    0,
                    dur,
                    per_bin[bin_id],
                    load_kg=load,
                    duration=dur,
                ),
            )
        return tasks

    def build_plan_from_order_pool(
        self,
        capacity: float,
        pending_order_ids: List[str],
        orders_dict: Dict[str, List[Tuple[str, int]]],
        robots: List[Tuple[str, float]],
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        1) Ung vien: don co du ton, tong khoi luong <= capacity xe.
        2) Knapsack 0/1 tren tung DON (khong chia nho).
        3) Gop dong hang; neu thieu ton do chong lan don, loai dan don den khi du.
        """
        candidates: List[Tuple[str, float, float]] = []
        for oid in pending_order_ids:
            if oid not in orders_dict:
                continue
            lines = orders_dict[oid]
            tw, tv, err = self.order_weight_value(lines)
            if err:
                continue
            if tw <= 0:
                continue
            if tw > capacity:
                continue
            candidates.append((oid, tw, tv))

        if not candidates:
            return None, "Khong co don hang ung vien (du ton va vua tai trong xe)."

        items = [(c[1], c[2], c[0]) for c in candidates]
        knapsack_dp_value, picked_idx, _pairs = knapsack_01(capacity, items)
        selected_oids = [candidates[i][0] for i in picked_idx]
        if not selected_oids:
            return None, "Knapsack khong chon duoc don nao cho tai trong nay."

        oid_to_val = {c[0]: c[2] for c in candidates}

        working = list(selected_oids)
        merged_lines: List[Tuple[str, int]] = []
        units_final: List[Tuple[float, float, str, int]] = []

        while True:
            merged_lines = merge_order_lines(working, orders_dict)
            units_final, err_u = self.allocate_order_to_units(merged_lines)
            if not err_u:
                break
            if len(working) <= 1:
                return None, "Khong the lay hang sau khi chon don: " + str(err_u)
            drop = min(working, key=lambda oid: (oid_to_val.get(oid, 0.0), oid))
            working.remove(drop)

        per_bin = self.units_to_per_bin_all(units_final)
        tasks = self.build_tasks(per_bin, units_final)
        robot_plan = assign_to_robots(tasks, robots)

        stock_delta: Dict[str, int] = {}
        for pid, qty in merged_lines:
            stock_delta[pid] = stock_delta.get(pid, 0) - int(qty)

        order_pool_display = [
            {"order_id": c[0], "weight_kg": round(c[1], 3), "value_usd": round(c[2], 2)}
            for c in candidates
        ]
        total_w = sum(u[0] for u in units_final)
        total_v = sum(u[1] for u in units_final)

        preview = {
            "ok": True,
            "order_knapsack_pool": order_pool_display,
            "selected_order_ids": list(working),
            "knapsack_orders_dp_value_usd": round(knapsack_dp_value, 2),
            "order_knapsack_max_value": round(
                sum(oid_to_val.get(oid, 0.0) for oid in working), 2,
            ),
            "merged_order_lines": list(merged_lines),
            "order_pick_total_weight_kg": round(total_w, 3),
            "order_pick_total_value_usd": round(total_v, 2),
            "units_total": len(units_final),
            "per_bin": {str(k): v for k, v in per_bin.items()},
            "tasks": tasks,
            "robot_plan": robot_plan,
            "gantt_all": format_multi_robot_gantt(robot_plan),
            "stock_delta": stock_delta,
            "avl_height": self._avl.get_height(),
        }
        detail = {"preview": preview, "per_bin_qty": per_bin}
        return detail, None


class Warehouse:
    """Trung tam: queue xe, pool PENDING_ORDERS, preview/commit."""

    def __init__(self) -> None:
        self.queue = TruckQueue()
        self.avl = AVLTree()
        self.orders: Dict[str, List[Tuple[str, int]]] = {}
        self.robots: List[Tuple[str, float]] = []
        self.pending_orders: List[str] = []
        self._inventory_rows: List[InventoryRow] = []
        self.transactions: List[Dict[str, Any]] = []
        self._pending: Optional[Dict[str, Any]] = None
        self._current_date = "2026-05-11"
        self._dispatch: Optional[DispatchCoordinator] = None
        self._reload_from_seed()

    def _reload_from_seed(self) -> None:
        from data import seed_data

        self.queue.load_from_seed(list(seed_data.TRUCKS_IN_QUEUE))
        self.orders = {oid: list(lines) for oid, lines in seed_data.ORDERS}
        self.robots = list(seed_data.ROBOTS)
        self.pending_orders = list(seed_data.PENDING_ORDERS)
        self._inventory_rows = [list(row) for row in seed_data.INVENTORY]
        self.avl = AVLTree()
        for row in self._inventory_rows:
            bin_id = int(row[0])
            data = {
                "product_id": row[1],
                "name": row[2],
                "weight": float(row[3]),
                "value": float(row[4]),
                "expiry": row[5],
                "qty": int(row[6]),
            }
            self.avl.insert(bin_id, data)
        self._dispatch = DispatchCoordinator(self.avl)

    def get_next_truck(self) -> Optional[Tuple[str, float]]:
        return self.queue.peek()

    def get_fefo_report(self) -> Dict[str, Any]:
        tuples_inv = [tuple(r) for r in self._inventory_rows]
        return sorter.fefo_report(tuples_inv, self._current_date)

    def search_product_in_avl(self, product_id: str) -> Optional[Tuple[int, Dict[str, Any]]]:
        return self.avl.search_product(product_id)

    def get_avl_visualization(self) -> str:
        return self.avl.visualize()

    def save_log(self, path: Optional[str] = None) -> None:
        p = path or _log_path()
        with open(p, "w", encoding="utf-8") as f:
            json.dump(self.transactions, f, ensure_ascii=False, indent=2)

    def cancel_pending_dispatch(self) -> None:
        self._pending = None

    def _row_index_for_bin(self, bin_id: int) -> int:
        for i, row in enumerate(self._inventory_rows):
            if int(row[0]) == bin_id:
                return i
        return -1

    def process_truck(self, confirm: bool = False) -> Dict[str, Any]:
        if confirm:
            return self._commit_pending()
        return self._run_dispatch_preview()

    def _run_dispatch_preview(self) -> Dict[str, Any]:
        if self.queue.is_empty():
            return {"ok": False, "error": "Hang doi xe trong bai dang trong."}

        truck = self.queue.dequeue()
        assert truck is not None
        truck_id, capacity = truck

        if not self.pending_orders:
            self.queue.prepend(truck)
            return {"ok": False, "error": "Pool PENDING_ORDERS dang trong."}

        assert self._dispatch is not None
        detail, err = self._dispatch.build_plan_from_order_pool(
            capacity,
            list(self.pending_orders),
            self.orders,
            self.robots,
        )
        if err:
            self.queue.prepend(truck)
            return {
                "ok": False,
                "error": err,
                "truck_id": truck_id,
            }
        assert detail is not None
        base_preview = detail["preview"]
        preview = {
            "ok": True,
            "truck_id": truck_id,
            "capacity": capacity,
            **base_preview,
        }
        self._pending = {
            "preview": preview,
            "per_bin_qty": detail["per_bin_qty"],
            "truck": truck,
            "selected_order_ids": list(base_preview["selected_order_ids"]),
        }
        return preview

    def _commit_pending(self) -> Dict[str, Any]:
        if not self._pending:
            return {"ok": False, "error": "Khong co phien xu ly preview de xac nhan."}

        per_bin: Dict[int, Dict[str, int]] = self._pending["per_bin_qty"]
        preview: Dict[str, Any] = dict(self._pending["preview"])
        truck: Tuple[str, float] = self._pending["truck"]
        selected_ids: List[str] = list(self._pending["selected_order_ids"])

        for bin_id, pmap in per_bin.items():
            idx = self._row_index_for_bin(int(bin_id))
            if idx < 0:
                continue
            row = self._inventory_rows[idx]
            pid = str(row[1])
            if pid in pmap:
                row[6] = int(row[6]) - int(pmap[pid])
                row[6] = max(0, int(row[6]))
            self.avl.insert(int(row[0]), {
                "product_id": row[1],
                "name": row[2],
                "weight": float(row[3]),
                "value": float(row[4]),
                "expiry": row[5],
                "qty": int(row[6]),
            })

        for oid in selected_ids:
            if oid in self.pending_orders:
                self.pending_orders.remove(oid)

        robot_ids: Dict[str, List[str]] = {}
        for rid, val in preview["robot_plan"].items():
            tlist = val["tasks"]
            robot_ids[str(rid)] = [t.task_id for t in tlist]  # type: ignore[union-attr]

        record = {
            "time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "truck_id": truck[0],
            "order_ids": selected_ids,
            "merged_lines": preview.get("merged_order_lines"),
            "robots": robot_ids,
        }
        self.transactions.append(record)
        self.save_log()
        self._pending = None
        preview["committed"] = True
        preview["ok"] = True
        return preview
