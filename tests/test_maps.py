"""Structural checks for every bundled register map."""
from __future__ import annotations

import pytest
import yaml

from conftest import MAPS

MAP_FILES = sorted(p.name for p in MAPS.glob("*.yaml"))

SENSOR_KEYS = {
    "name", "unique_id", "register_type", "address", "count", "scale", "offset",
    "unit_of_measurement", "device_class", "state_class", "signed", "word_order",
    "options", "mask", "icon", "enabled_default", "precision", "entity_category",
    "high_address", "sum_addresses",
}
CONTROL_TYPES = {"switch", "select", "select32", "number", "number32", "time"}
STATE_CLASSES = {None, "measurement", "total", "total_increasing"}


def load(name: str) -> dict:
    with open(MAPS / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def as_int(value) -> int:
    return int(str(value), 0)


@pytest.mark.parametrize("map_file", MAP_FILES)
def test_sensors_are_well_formed(map_file):
    sensors = load(map_file)["sensors"]
    assert sensors
    uids = [s["unique_id"] for s in sensors]
    assert len(uids) == len(set(uids)), "duplicate sensor unique_id"
    for s in sensors:
        assert set(s) <= SENSOR_KEYS, f"{s['name']}: unknown keys {set(s) - SENSOR_KEYS}"
        assert s.get("register_type", "holding") in ("holding", "input")
        assert 0 <= s["address"] <= 0xFFFF
        count = s.get("count", 1)
        assert count in (1, 2), s["name"]
        assert s.get("word_order", "high_low") in ("high_low", "low_high")
        if "high_address" in s:
            assert count == 2, f"{s['name']}: high_address needs count 2"
            assert s["high_address"] > s["address"] + 1
        assert s.get("state_class") in STATE_CLASSES
        if s.get("device_class") == "energy":
            assert s.get("state_class") == "total_increasing", s["name"]
        if "options" in s:
            assert all(isinstance(k, int) for k in s["options"])


@pytest.mark.parametrize("map_file", MAP_FILES)
def test_controls_are_well_formed(map_file):
    controls = load(map_file)["controls"]
    uids = [c["unique_id"] for c in controls]
    assert len(uids) == len(set(uids)), "duplicate control unique_id"
    for c in controls:
        assert c["type"] in CONTROL_TYPES, c["name"]
        addr = c.get("address", c.get("base_address"))
        assert isinstance(addr, int) and 0 < addr <= 0xFFFF, c["name"]
        if c["type"] in ("number", "number32"):
            assert c.get("min", 0) < c.get("max", 100), c["name"]
            if c.get("min", 0) < 0:
                assert c.get("signed"), f"{c['name']}: negative min needs signed"
            raw_max = c.get("max", 100) * c.get("write_factor", 1)
            assert raw_max <= (0x7FFF if c.get("signed") else 0xFFFF), c["name"]
        if c["type"] in ("select", "select32"):
            values = [o["value"] for o in c["options"]]
            assert len(values) == len(set(values)), c["name"]
            if "mask" in c and c["type"] == "select":
                mask = as_int(c["mask"])
                assert all(v & ~mask == 0 for v in values), f"{c['name']}: option outside mask"
        if c["type"] == "switch" and "mask" in c:
            mask = as_int(c["mask"])
            assert as_int(c.get("on_value", mask)) & ~mask == 0, c["name"]


@pytest.mark.parametrize("map_file", MAP_FILES)
def test_masked_bits_do_not_overlap(map_file):
    """Two controls sharing a packed register must own different bits."""
    owners: dict[int, int] = {}
    for c in load(map_file)["controls"]:
        if c["type"] not in ("switch", "select") or "mask" not in c:
            continue
        mask = as_int(c["mask"])
        assert owners.get(c["address"], 0) & mask == 0, f"{c['name']}: bits already used"
        owners[c["address"]] = owners.get(c["address"], 0) | mask


def test_every_model_points_to_a_bundled_map(models):
    for key, cfg in models.MODELS.items():
        assert (MAPS / cfg["map"]).is_file(), key
    assert models.DEFAULT_MODEL in models.MODELS


def test_single_phase_models_are_offered(models):
    one_phase = {k for k, cfg in models.MODELS.items() if cfg["map"] == "sun_1ph_hybrid.yaml"}
    assert {"sun_sg05lp1_1ph", "sun_sg04lp1_1ph", "sun_sg03lp1_1ph"} <= one_phase
    for key in one_phase:
        assert "experimental" in models.MODELS[key]["label"]
    assert models.get_model("sun_sg05lp1_1ph")["map"] == "sun_1ph_hybrid.yaml"
