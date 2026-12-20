"""Sanity checks on the bundled register map."""
from __future__ import annotations


def test_unique_ids_are_unique(register_map):
    uids = [s["unique_id"] for s in register_map["sensors"]] + [c["unique_id"] for c in register_map["controls"]]
    dupes = {u for u in uids if uids.count(u) > 1}
    assert not dupes


def test_number_limits_are_consistent(register_map):
    for control in register_map["controls"]:
        if control["type"] in ("number", "number32"):
            assert control.get("min", 0) <= control.get("max", 100), control["unique_id"]


def test_tou_start_registers(register_map):
    starts = {c["unique_id"]: c["address"] for c in register_map["controls"] if c["unique_id"].startswith("tou_time_")}
    assert starts == {f"tou_time_{n}": 147 + n for n in range(1, 7)}
