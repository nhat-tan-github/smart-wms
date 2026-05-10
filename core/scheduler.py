# -*- coding: utf-8 -*-
"""Lap lich robot: duration theo bin, sap duration giam dan, gan robot ranh som + suc nang."""

from typing import Dict, List, Tuple


class Task:
    __slots__ = (
        "task_id",
        "bin_id",
        "start_time",
        "end_time",
        "items",
        "assigned_robot",
        "load_kg",
        "duration",
    )

    def __init__(
        self,
        task_id: str,
        bin_id: int,
        start_time: int,
        end_time: int,
        items: Dict[str, int],
        assigned_robot: str = "",
        load_kg: float = 0.0,
        duration: int = 2,
    ) -> None:
        self.task_id = task_id
        self.bin_id = bin_id
        self.start_time = start_time
        self.end_time = end_time
        self.items = dict(items)
        self.assigned_robot = assigned_robot
        self.load_kg = float(load_kg)
        self.duration = int(duration)

    def __repr__(self) -> str:
        return "Task({0}, bin={1}, [{2},{3}], dur={4}, load={5}kg, r={6}, {7})".format(
            self.task_id,
            self.bin_id,
            self.start_time,
            self.end_time,
            self.duration,
            round(self.load_kg, 3),
            self.assigned_robot,
            self.items,
        )


def compute_task_duration(bin_id: int) -> int:
    """
    Gia lap: khoang cach dock -> bin + thoi gian lay hang.
    Moi bin 2-4 don vi thoi gian: 2 + (bin_id mod 3) -> {2,3,4}.
    """
    return 2 + (abs(int(bin_id)) % 3)


def activity_selection(tasks: List[Task]) -> List[Task]:
    """Giu lai cho benchmark — khong dung trong assign_to_robots."""
    ordered = sorted(tasks, key=lambda t: t.end_time)
    chosen: List[Task] = []
    last_end = -1
    for t in ordered:
        if t.start_time >= last_end:
            chosen.append(t)
            last_end = t.end_time
    return chosen


def assign_to_robots(
    tasks: List[Task], robots: List[Tuple[str, float]],
) -> Dict[str, Dict[str, object]]:
    """
    1) Sap task theo duration giam dan (uu tien task lau / nang).
    2) Moi task: chon robot du suc nang (load_kg <= suc nang) co available_time nho nhat.
    3) start = max(available[robot], 0), end = start + duration, cap nhat available = end.
    4) Robot khong du suc nang thi bo qua; neu khong con robot du suc nang -> gan robot suc nang lon nhat.
    """
    if not robots:
        return {}

    robot_ids = [str(r[0]) for r in robots]
    lift_kg: Dict[str, float] = {str(r[0]): float(r[1]) for r in robots}
    available: Dict[str, int] = {rid: 0 for rid in robot_ids}

    sorted_tasks = sorted(
        tasks,
        key=lambda t: (-t.duration, -t.load_kg, t.bin_id, t.task_id),
    )
    placed: List[Task] = []

    for t in sorted_tasks:
        dur = max(1, t.duration)
        load = float(t.load_kg)

        capable = [rid for rid in robot_ids if lift_kg[rid] >= load]
        if not capable:
            capable = [max(robot_ids, key=lambda rid: (lift_kg[rid], rid))]

        r_pick = min(capable, key=lambda rid: (available[rid], rid))
        start = max(available[r_pick], 0)
        end = start + dur
        available[r_pick] = end

        nt = Task(
            t.task_id,
            t.bin_id,
            start,
            end,
            dict(t.items),
            assigned_robot=r_pick,
            load_kg=load,
            duration=dur,
        )
        placed.append(nt)

    result: Dict[str, Dict[str, object]] = {}
    for rid in robot_ids:
        r_tasks = [x for x in placed if x.assigned_robot == rid]
        r_tasks.sort(key=lambda x: (x.start_time, x.bin_id))
        horizon = _compute_horizon(placed)
        result[rid] = {
            "tasks": r_tasks,
            "gantt": generate_gantt_ascii(r_tasks, rid, horizon=horizon),
        }
    return result


def _compute_horizon(all_placed: List[Task]) -> int:
    mx = 0
    for t in all_placed:
        mx = max(mx, t.end_time)
    return int(min(128, max(32, mx + 4)))


def generate_gantt_ascii(
    tasks: List[Task], robot_id: str, horizon: int = 48,
) -> str:
    """Mot dong: '#' ban, '.' ranh; bat dau tu cot 0."""
    line = ["."] * horizon
    for t in tasks:
        for slot in range(max(0, t.start_time), min(horizon, t.end_time)):
            line[slot] = "#"
    return "{0}: {1}".format(robot_id, "".join(line))


def format_multi_robot_gantt(robot_plan: Dict[str, Dict[str, object]]) -> str:
    lines_out: List[str] = []
    for rid in sorted(robot_plan.keys()):
        pack = robot_plan[rid]
        lines_out.append(str(pack.get("gantt", "")))
    return "\n".join(lines_out)
