"""Time-of-use controls."""
from __future__ import annotations


def _starts(controls):
    return {c["unique_id"]: c for c in controls if c["unique_id"].startswith("tou_time_")}


def test_sell_switches_share_slot_registers_without_overlapping_charge_bits(controls):
    sells = [c for c in controls if c["unique_id"].startswith("tou_sell_")]
    assert [c["unique_id"] for c in sells] == [f"tou_sell_{n}" for n in range(1, 7)]
    by_id = {c["unique_id"]: c for c in controls}
    for slot, sell in enumerate(sells, 1):
        charge = by_id[f"tou_charge_{slot}"]
        assert sell["type"] == "switch"
        assert sell["register_type"] == "holding"
        assert sell["address"] == charge["address"] == 171 + slot
        assert sell["mask"] == 0x20
        assert sell["mask"] & charge["mask"] == 0


def test_one_end_per_slot(tou, controls):
    ends = tou.derive_tou_end_controls(controls)
    assert [c["unique_id"] for c in ends] == [f"tou_end_{n}" for n in range(1, 7)]
    assert [c["name"] for c in ends] == [f"TOU {n} End" for n in range(1, 7)]
    assert all(c["type"] == "time" for c in ends)


def test_end_writes_the_next_slot_start(tou, controls):
    starts = _starts(controls)
    ends = {c["unique_id"]: c for c in tou.derive_tou_end_controls(controls)}
    for slot in range(1, 6):
        nxt = starts[f"tou_time_{slot + 1}"]
        assert ends[f"tou_end_{slot}"]["address"] == nxt["address"]
        assert ends[f"tou_end_{slot}"]["read_unique_id"] == nxt["read_unique_id"]
    # Slot 6 ends where slot 1 starts.
    assert ends["tou_end_6"]["address"] == starts["tou_time_1"]["address"] == 148
    assert ends["tou_end_1"]["address"] == 149
    assert ends["tou_end_5"]["address"] == 153


def test_existing_controls_are_untouched(tou, controls):
    before = [dict(c) for c in controls]
    ends = tou.derive_tou_end_controls(controls)
    assert controls == before
    assert not {c["unique_id"] for c in ends} & {c["unique_id"] for c in controls}


def test_end_refreshes_after_write(tou, controls):
    for control in tou.derive_tou_end_controls(controls):
        assert control["refresh_after_write"] is True


def test_no_slots_no_ends(tou):
    assert tou.derive_tou_end_controls([]) == []
    single = [{"type": "time", "unique_id": "tou_time_1", "address": 148, "read_unique_id": "rb"}]
    assert tou.derive_tou_end_controls(single) == []


def test_ends_already_in_map_are_not_duplicated(tou, controls):
    extra = {"type": "time", "unique_id": "tou_end_3", "address": 151}
    ends = tou.derive_tou_end_controls([*controls, extra])
    assert "tou_end_3" not in {c["unique_id"] for c in ends}
    assert len(ends) == 5
