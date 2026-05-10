# -*- coding: utf-8 -*-
"""Merge sort theo hạn dùng, FEFO, kiểm tra tồn thấp."""

from datetime import datetime
from typing import Any, Dict, List, Tuple

InventoryRow = Tuple[Any, ...]


def _parse_date(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d")


def merge_sort_by_expiry(inventory: List[InventoryRow]) -> List[InventoryRow]:
    """Sắp xếp theo ngày hết hạn tăng dần (FEFO)."""
    if len(inventory) <= 1:
        return list(inventory)
    mid = len(inventory) // 2
    left = merge_sort_by_expiry(inventory[:mid])
    right = merge_sort_by_expiry(inventory[mid:])
    return _merge_by_expiry(left, right)


def _merge_by_expiry(
    left: List[InventoryRow], right: List[InventoryRow]
) -> List[InventoryRow]:
    i = j = 0
    out: List[InventoryRow] = []
    while i < len(left) and j < len(right):
        dl = _parse_date(str(left[i][5]))
        dr = _parse_date(str(right[j][5]))
        if dl <= dr:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def check_low_stock(inventory: List[InventoryRow], threshold: int) -> List[InventoryRow]:
    return [row for row in inventory if int(row[6]) < threshold]


def fefo_report(
    inventory: List[InventoryRow], current_date: str
) -> Dict[str, Any]:
    sorted_items = merge_sort_by_expiry(inventory)
    cur = _parse_date(current_date)
    expiring_soon: List[InventoryRow] = []
    for row in sorted_items:
        exp = _parse_date(str(row[5]))
        delta = (exp - cur).days
        if 0 <= delta <= 30:
            expiring_soon.append(row)

    low_stock = check_low_stock(inventory, 10)
    total_value = 0.0
    for row in inventory:
        qty = int(row[6])
        unit = float(row[4])
        total_value += qty * unit

    return {
        "sorted_items": sorted_items,
        "expiring_soon": expiring_soon,
        "low_stock": low_stock,
        "total_value": total_value,
    }
