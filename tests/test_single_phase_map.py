"""Checks specific to the experimental single-phase (LP1) map."""
from __future__ import annotations

import pytest
import yaml

from conftest import MAPS

with open(MAPS / "sun_1ph_hybrid.yaml", encoding="utf-8") as _f:
    MAP = yaml.safe_load(_f)
SENSORS = {s["unique_id"]: s for s in MAP["sensors"]}
CONTROLS = {c["unique_id"]: c for c in MAP["controls"]}


def test_every_control_is_disabled_by_default():
    """Untested on hardware: nothing may write unless the user opts in."""
    enabled = [c["name"] for c in MAP["controls"] if c.get("enabled_default", True)]
    assert enabled == []


@pytest.mark.parametrize(
    "uid, address",
    [
        ("run_state", 59),
        ("pv1_voltage", 109), ("pv1_current", 110), ("pv1_power", 186),
        ("pv2_voltage", 111), ("pv2_current", 112), ("pv2_power", 187),
        ("battery_temperature", 182), ("battery_voltage", 183), ("battery_soc", 184),
        ("battery_power", 190), ("battery_current", 191),
        ("grid_voltage", 150), ("grid_frequency", 79), ("grid_power", 169),
        ("inverter_power", 175), ("load_power", 178),
        ("pv_energy_today", 108), ("pv_energy_total", 96),
        ("battery_charge_total", 72), ("battery_discharge_total", 74),
        ("grid_import_total", 78), ("grid_export_total", 81), ("load_energy_total", 85),
        ("battery_control_mode", 213),
    ],
)
def test_sensor_addresses(uid, address):
    assert SENSORS[uid]["address"] == address


def test_signed_and_scaled_values():
    for uid in ("battery_power", "battery_current", "grid_power", "inverter_power", "load_power"):
        assert SENSORS[uid].get("signed") is True, uid
    assert SENSORS["battery_temperature"]["offset"] == 1000
    assert SENSORS["battery_voltage"]["scale"] == 0.01


def test_lifetime_counters_are_low_word_first():
    totals = [s for s in MAP["sensors"] if s.get("count") == 2]
    assert len(totals) == 6
    for s in totals:
        assert s["word_order"] == "low_high", s["name"]
    assert SENSORS["grid_import_total"]["high_address"] == 80


@pytest.mark.parametrize(
    "uid, address",
    [
        ("work_mode", 244), ("energy_pattern", 243), ("max_sell_power", 245),
        ("solar_sell", 247), ("tou_enable", 248), ("grid_charge_enable", 232),
        ("grid_charge_current", 230), ("batt_max_charge_current", 210),
        ("batt_max_discharge_current", 211), ("batt_shutdown_soc", 217),
        ("batt_shutdown_v", 220),
    ],
)
def test_control_addresses(uid, address):
    assert CONTROLS[uid]["address"] == address


def test_time_of_use_layout():
    for n in range(1, 7):
        assert CONTROLS[f"tou_time_{n}"]["address"] == 249 + n
        assert CONTROLS[f"tou_time_{n}"]["type"] == "time"
        assert CONTROLS[f"tou_power_{n}"]["address"] == 255 + n
        assert CONTROLS[f"tou_voltage_{n}"]["address"] == 261 + n
        assert CONTROLS[f"tou_voltage_{n}"]["write_factor"] == 100
        assert CONTROLS[f"tou_soc_{n}"]["address"] == 267 + n
        assert CONTROLS[f"tou_charge_{n}"]["address"] == 273 + n
    days = [c for c in MAP["controls"] if c["unique_id"].startswith("tou_day_")]
    assert sorted(int(str(c["mask"]), 0) for c in days) == [1 << i for i in range(1, 8)]


def test_no_overlap_with_three_phase_live_block():
    """The 1-phase map must not read the 3-phase realtime block (500+)."""
    assert max(s["address"] for s in MAP["sensors"]) < 500


def test_tou_end_controls_follow_the_single_phase_slots(tou, single_phase_controls):
    """TOU N End writes the next slot's start (250-255) and stays disabled."""
    ends = {c["unique_id"]: c for c in tou.derive_tou_end_controls(single_phase_controls)}
    assert [ends[f"tou_end_{n}"]["address"] for n in range(1, 7)] == [251, 252, 253, 254, 255, 250]
    assert all(c["enabled_default"] is False for c in ends.values())


def test_single_phase_models_have_no_three_phase_limits(models, single_phase_controls):
    """LP1 entries cover whole families, so they keep the map's own limits."""
    for key, cfg in models.MODELS.items():
        if cfg["map"] == "sun_1ph_hybrid.yaml":
            assert not cfg.get("limits"), key
            assert models.apply_model_limits(single_phase_controls, key) == single_phase_controls
