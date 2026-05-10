# -*- coding: utf-8 -*-
"""Du lieu mau cho WMS — khong phu thuoc thu vien ngoai, tuong thich Python 3.8."""

# (bin_id, product_id, ten_san_pham, can_nang_kg, gia_tri_usd, ngay_het_han, so_luong_ton)
INVENTORY = [
    (101, "P01", "Laptop Pro 14", 2.1, 1200.0, "2026-08-15", 4),
    (102, "P02", "Man hinh 27 inch", 5.5, 350.0, "2026-06-01", 6),
    (103, "P03", "Ban phim co", 0.8, 120.0, "2027-01-10", 20),
    (104, "P04", "Chuot khong day", 0.15, 45.0, "2026-04-20", 30),
    (105, "P01", "Laptop Pro 14", 2.1, 1200.0, "2026-07-01", 2),
    (106, "P05", "Loa Bluetooth", 1.2, 89.0, "2026-03-15", 12),
    (107, "P06", "O cung SSD 1TB", 0.05, 95.0, "2028-12-01", 25),
    (108, "P07", "Bo nguon 750W", 2.5, 110.0, "2026-05-10", 8),
    (109, "P02", "Man hinh 27 inch", 5.5, 350.0, "2026-09-01", 4),
    (110, "P08", "Webcam HD", 0.3, 65.0, "2026-02-28", 15),
]

# (order_id, [(product_id, quantity), ...]) — pool don hang
ORDERS = [
    ("ORD001", [("P01", 1), ("P03", 2), ("P04", 3)]),
    ("ORD002", [("P02", 1), ("P06", 2)]),
    ("ORD003", [("P01", 1), ("P02", 1), ("P07", 1)]),
    ("ORD004", [("P05", 4), ("P08", 2)]),
    ("ORD005", [("P03", 5), ("P07", 2), ("P01", 1)]),
]

# (truck_id, capacity_kg) — khong gan san don hang
TRUCKS_IN_QUEUE = [
    ("TRUCK-01", 12.0),
    ("TRUCK-02", 25.0),
    ("TRUCK-03", 18.0),
    ("TRUCK-04", 8.0),
    ("TRUCK-05", 30.0),
]

# Cac order_id chua xu ly (pool cho Knapsack cap xe)
PENDING_ORDERS = ["ORD001", "ORD002", "ORD003", "ORD004", "ORD005"]

# (robot_id, suc_nang_toi_da_kg)
ROBOTS = [
    ("ROBOT-1", 50.0),
    ("ROBOT-2", 40.0),
    ("ROBOT-3", 35.0),
]
