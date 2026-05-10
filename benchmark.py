# -*- coding: utf-8 -*-
"""
So sanh hieu suat thuat toan — chay tu thu muc smart-wms: python benchmark.py
Hoac goi tu main option 5.
"""

from __future__ import annotations

import os
import random
import sys
import time
from typing import Any, List, Optional, Tuple

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.avl_tree import AVLTree
from core.knapsack import knapsack_01, knapsack_greedy
from core.sorter import merge_sort_by_expiry


class BSTNode:
    __slots__ = ("key", "payload", "left", "right")

    def __init__(self, key: int, payload: Any) -> None:
        self.key = key
        self.payload = payload
        self.left: Optional["BSTNode"] = None
        self.right: Optional["BSTNode"] = None


class SimpleBST:
    """BST thuong (khong can bang) — chi dung cho benchmark."""

    def __init__(self) -> None:
        self.root: Optional[BSTNode] = None

    def insert(self, key: int, payload: Any) -> None:
        self.root = self._insert(self.root, key, payload)

    def _insert(self, node: Optional[BSTNode], key: int, payload: Any) -> BSTNode:
        if node is None:
            return BSTNode(key, payload)
        if key < node.key:
            node.left = self._insert(node.left, key, payload)
        elif key > node.key:
            node.right = self._insert(node.right, key, payload)
        else:
            node.payload = payload
        return node

    def search(self, key: int) -> Optional[Any]:
        cur = self.root
        while cur:
            if key == cur.key:
                return cur.payload
            if key < cur.key:
                cur = cur.left
            else:
                cur = cur.right
        return None


def _quick_sort_dates(arr: List[Tuple[Any, ...]]) -> List[Tuple[Any, ...]]:
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[len(arr) // 2][5]
    left = [x for x in arr if str(x[5]) < str(pivot)]
    mid = [x for x in arr if str(x[5]) == str(pivot)]
    right = [x for x in arr if str(x[5]) > str(pivot)]
    return _quick_sort_dates(left) + mid + _quick_sort_dates(right)


def run_benchmark() -> None:
    random.seed(42)
    n_bins = 10000
    n_items_kp = 38
    n_sort = 100000

    print("\n" + "=" * 60)
    print(" BENCHMARK - AVL vs BST, Knapsack DP vs Greedy, Merge vs Quick")
    print("=" * 60)

    # --- AVL vs BST ---
    keys = list(range(n_bins))
    random.shuffle(keys)
    avl = AVLTree()
    bst = SimpleBST()

    t0 = time.perf_counter()
    for k in keys:
        avl.insert(k, {"product_id": "P", "qty": 1})
    t_avl_ins = time.perf_counter() - t0

    t0 = time.perf_counter()
    for k in keys:
        bst.insert(k, {"product_id": "P", "qty": 1})
    t_bst_ins = time.perf_counter() - t0

    find_keys = random.sample(keys, 2000)
    t0 = time.perf_counter()
    for k in find_keys:
        avl.search_bin(k)
    t_avl_find = time.perf_counter() - t0

    t0 = time.perf_counter()
    for k in find_keys:
        bst.search(k)
    t_bst_find = time.perf_counter() - t0

    # --- Knapsack ---
    kp_items = [
        (random.uniform(0.5, 5.0), random.uniform(10.0, 500.0), "P{0}".format(i % 10))
        for i in range(n_items_kp)
    ]
    cap = 18.0

    t0 = time.perf_counter()
    v_dp, _idx, pairs_dp = knapsack_01(cap, kp_items)
    t_dp = time.perf_counter() - t0

    t0 = time.perf_counter()
    v_gr, _idx2, pairs_gr = knapsack_greedy(cap, kp_items)
    t_gr = time.perf_counter() - t0

    # --- Sort 100k ---
    base_rows = [
        (
            i,
            "PX",
            "Item",
            1.0,
            10.0,
            "2026-{0:02d}-{1:02d}".format((i % 12) + 1, (i % 28) + 1),
            5,
        )
        for i in range(n_sort)
    ]
    rows = list(base_rows)

    t0 = time.perf_counter()
    merge_sort_by_expiry(rows)
    t_merge = time.perf_counter() - t0

    rows2 = list(base_rows)
    t0 = time.perf_counter()
    _quick_sort_dates(rows2)
    t_quick = time.perf_counter() - t0

    print("\n{0:25} {1:>14} {2:>14}".format("", "Thoi gian (s)", "Ghi chu"))
    print("-" * 60)
    print("{0:25} {1:14.6f} {2}".format("AVL chen " + str(n_bins), t_avl_ins, "nodes"))
    print("{0:25} {1:14.6f}".format("BST chen " + str(n_bins), t_bst_ins))
    print("{0:25} {1:14.6f} {2}".format("AVL tim kiem 2000 lan", t_avl_find, ""))
    print("{0:25} {1:14.6f}".format("BST tim kiem 2000 lan", t_bst_find))
    print("-" * 60)
    print(
        "{0:25} {1:14.6f} {2}".format(
            "Knapsack DP (" + str(n_items_kp) + " item)", t_dp,
            "gia tri={0:.2f}".format(v_dp),
        )
    )
    print(
        "{0:25} {1:14.6f} {2}".format(
            "Knapsack Greedy", t_gr, "gia tri={0:.2f}".format(v_gr),
        )
    )
    print("-" * 60)
    print(
        "{0:25} {1:14.6f}".format("Merge sort " + str(n_sort) + " dong", t_merge),
    )
    print(
        "{0:25} {1:14.6f}".format("Quick sort (ngay) " + str(n_sort), t_quick),
    )
    print("=" * 60)


if __name__ == "__main__":
    run_benchmark()
