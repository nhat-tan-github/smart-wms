# -*- coding: utf-8 -*-
"""Hang doi FIFO cho xe tai — Single Responsibility."""

from typing import List, Optional, Tuple


class TruckQueue:
    """Quan ly xe cho theo FIFO."""

    def __init__(self) -> None:
        self._items: List[Tuple[str, float]] = []

    def enqueue(self, truck_id: str, capacity: float) -> None:
        self._items.append((truck_id, capacity))

    def dequeue(self) -> Optional[Tuple[str, float]]:
        if self.is_empty():
            return None
        return self._items.pop(0)

    def prepend(self, truck: Tuple[str, float]) -> None:
        """Dua xe lai dau hang (khi xu ly loi truoc khi hoan tat)."""
        self._items.insert(0, truck)

    def peek(self) -> Optional[Tuple[str, float]]:
        if self.is_empty():
            return None
        return self._items[0]

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def size(self) -> int:
        return len(self._items)

    def view_all(self) -> List[Tuple[str, float]]:
        return list(self._items)

    def load_from_seed(self, trucks: List[Tuple[str, float]]) -> None:
        self._items = list(trucks)
