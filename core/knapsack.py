# -*- coding: utf-8 -*-
"""Knapsack 0/1 (DP) và greedy để so sánh — tương thích Python 3.8."""

from typing import Dict, List, Tuple


def knapsack_01(
    capacity: float,
    items: List[Tuple[float, float, str]],
) -> Tuple[float, List[int], List[Tuple[str, int]]]:
    """
    items: mỗi phần tử (weight, value, product_id) — mỗi đơn vị là một item riêng.
    Trả về (max_value, selected_indices, selected_agg) với selected_agg là (product_id, qty).
    """
    n = len(items)
    if n == 0 or capacity <= 0:
        return 0.0, [], []

    scale = 100
    cap_int = int(round(capacity * scale))
    weights_int = [max(1, int(round(w * scale))) for w, _, _ in items]
    values = [v for _, v, _ in items]

    dp = [[0.0] * (cap_int + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        wi = weights_int[i - 1]
        vi = values[i - 1]
        for w in range(cap_int + 1):
            dp[i][w] = dp[i - 1][w]
            if wi <= w:
                cand = dp[i - 1][w - wi] + vi
                if cand > dp[i][w]:
                    dp[i][w] = cand

    w = cap_int
    picked_indices: List[int] = []
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            picked_indices.append(i - 1)
            w -= weights_int[i - 1]

    picked_indices.reverse()
    agg: Dict[str, int] = {}
    for idx in picked_indices:
        pid = items[idx][2]
        agg[pid] = agg.get(pid, 0) + 1

    selected_pairs = sorted(agg.items(), key=lambda x: x[0])
    max_val = dp[n][cap_int]
    return max_val, picked_indices, selected_pairs


def knapsack_greedy(
    capacity: float,
    items: List[Tuple[float, float, str]],
) -> Tuple[float, List[int], List[Tuple[str, int]]]:
    """Tham lam theo value/weight — không đảm bảo tối ưu."""
    indexed = [(w, v, p, i) for i, (w, v, p) in enumerate(items) if w > 0]
    indexed.sort(key=lambda x: x[1] / x[0], reverse=True)

    remain = capacity
    total_val = 0.0
    picked: Dict[str, int] = {}
    picked_idx: List[int] = []
    for w, v, p, i in indexed:
        if w <= remain:
            remain -= w
            total_val += v
            picked[p] = picked.get(p, 0) + 1
            picked_idx.append(i)

    picked_idx.sort()
    return total_val, picked_idx, sorted(picked.items(), key=lambda x: x[0])
