# -*- coding: utf-8 -*-
"""Cây AVL quản lý bin theo bin_id — tự cân bằng."""

from typing import Any, Dict, List, Optional, Tuple

ProductData = Dict[str, Any]


class AVLNode:
    __slots__ = ("bin_id", "data", "left", "right", "height")

    def __init__(self, bin_id: int, data: ProductData) -> None:
        self.bin_id = bin_id
        self.data = data
        self.left: Optional["AVLNode"] = None
        self.right: Optional["AVLNode"] = None
        self.height = 1


class AVLTree:
    """Cây AVL, key = bin_id."""

    def __init__(self) -> None:
        self.root: Optional[AVLNode] = None

    def _height(self, node: Optional[AVLNode]) -> int:
        return node.height if node else 0

    def _balance_factor(self, node: AVLNode) -> int:
        return self._height(node.left) - self._height(node.right)

    def _update_height(self, node: AVLNode) -> None:
        node.height = 1 + max(self._height(node.left), self._height(node.right))

    def _rotate_right(self, y: AVLNode) -> AVLNode:
        x = y.left
        assert x is not None
        t2 = x.right
        x.right = y
        y.left = t2
        self._update_height(y)
        self._update_height(x)
        return x

    def _rotate_left(self, x: AVLNode) -> AVLNode:
        y = x.right
        assert y is not None
        t2 = y.left
        y.left = x
        x.right = t2
        self._update_height(x)
        self._update_height(y)
        return y

    def _balance(self, z: AVLNode) -> AVLNode:
        bf = self._balance_factor(z)
        if bf > 1:
            if z.left is not None and self._balance_factor(z.left) < 0:
                z.left = self._rotate_left(z.left)
            return self._rotate_right(z)
        if bf < -1:
            if z.right is not None and self._balance_factor(z.right) > 0:
                z.right = self._rotate_right(z.right)
            return self._rotate_left(z)
        return z

    def insert(self, bin_id: int, product_data: ProductData) -> None:
        self.root = self._insert(self.root, bin_id, product_data)

    def _insert(
        self, node: Optional[AVLNode], bin_id: int, data: ProductData
    ) -> AVLNode:
        if node is None:
            return AVLNode(bin_id, data)
        if bin_id < node.bin_id:
            node.left = self._insert(node.left, bin_id, data)
        elif bin_id > node.bin_id:
            node.right = self._insert(node.right, bin_id, data)
        else:
            node.data = data
            return node
        self._update_height(node)
        return self._balance(node)

    def search_bin(self, bin_id: int) -> Optional[ProductData]:
        cur = self.root
        while cur:
            if bin_id == cur.bin_id:
                return cur.data
            if bin_id < cur.bin_id:
                cur = cur.left
            else:
                cur = cur.right
        return None

    def search_product(self, product_id: str) -> Optional[Tuple[int, ProductData]]:
        found = self.search_all_bins_with_product(product_id)
        return found[0] if found else None

    def search_all_bins_with_product(self, product_id: str) -> List[Tuple[int, ProductData]]:
        """Tất cả bin chứa product_id (theo thứ tự in-order theo bin_id)."""
        out: List[Tuple[int, ProductData]] = []

        def inorder(n: Optional[AVLNode]) -> None:
            if n is None:
                return
            inorder(n.left)
            if n.data.get("product_id") == product_id:
                out.append((n.bin_id, dict(n.data)))
            inorder(n.right)

        inorder(self.root)
        return out

    def get_height(self) -> int:
        return self._height(self.root)

    def visualize(self) -> str:
        lines: List[str] = []
        if self.root is None:
            return "(empty tree)\n"

        def walk(n: Optional[AVLNode], prefix: str, is_last: bool) -> None:
            if n is None:
                return
            connector = "`-- " if is_last else "|-- "
            pid = n.data.get("product_id", "?")
            lines.append("{0}{1}bin={2} prod={3} h={4}".format(
                prefix, connector, n.bin_id, pid, n.height,
            ))
            child_prefix = prefix + ("    " if is_last else "|   ")
            children = [c for c in (n.left, n.right) if c is not None]
            for i, ch in enumerate(children):
                walk(ch, child_prefix, i == len(children) - 1)

        walk(self.root, "", True)
        return "\n".join(lines) + "\n"
