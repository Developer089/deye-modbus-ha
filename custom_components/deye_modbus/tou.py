"""Derived "TOU N End" controls for the time-of-use schedule.

The inverter stores only the start of each of its six time-of-use slots
(registers 148-153, decimal HHMM). There is no end-time register: slot N runs
until slot N+1 starts, and slot 6 runs until slot 1 starts the next day.

To match the way schedules are usually thought about, every "TOU N Time"
control gets a companion "TOU N End" time control. It reads and writes the
start register of the *next* slot, so changing "TOU 1 End" moves the start of
slot 2 (and "TOU 6 End" moves the start of slot 1). The existing controls are
not changed.

This module must not import Home Assistant: the tests load it on its own.
"""
from __future__ import annotations
import re
from typing import Any

_START_UID = re.compile(r"^tou_time_(\d+)$")


def derive_tou_end_controls(controls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return one "TOU N End" control per TOU slot found in ``controls``.

    Expects the controls after the read-back sensors were injected, so every
    start control carries its ``read_unique_id``. Returns an empty list when
    the map has fewer than two TOU slots.
    """
    starts: dict[int, dict[str, Any]] = {}
    for control in controls:
        if control.get("type") != "time":
            continue
        match = _START_UID.match(str(control.get("unique_id", "")))
        if match:
            starts[int(match.group(1))] = control
    slots = sorted(starts)
    if len(slots) < 2:
        return []
    existing = {c.get("unique_id") for c in controls}
    derived: list[dict[str, Any]] = []
    for index, slot in enumerate(slots):
        start = starts[slot]
        following = starts[slots[(index + 1) % len(slots)]]
        uid = f"tou_end_{slot}"
        if uid in existing:
            continue
        control: dict[str, Any] = {
            "type": "time",
            "name": f"TOU {slot} End",
            "unique_id": uid,
            "register_type": "holding",
            "address": int(following["address"]),
            "read_unique_id": following.get("read_unique_id"),
            "icon": "mdi:clock-end",
            "entity_category": start.get("entity_category", "config"),
            "enabled_default": start.get("enabled_default", True),
            # Another entity shows the same register; poll right after a write
            # so it does not lag behind until the next scan.
            "refresh_after_write": True,
            "same_register_as": following.get("name"),
        }
        if "step_minutes" in start:
            control["step_minutes"] = start["step_minutes"]
        derived.append(control)
    return derived
