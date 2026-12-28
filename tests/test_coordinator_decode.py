"""Decoding and read batching in the coordinator."""
from __future__ import annotations

import asyncio

import pytest


@pytest.fixture
def make(coordinator_module):
    def _make(registers):
        return coordinator_module.DeyeModbusCoordinator(
            hass=None, host="localhost", port=502, unit_id=1,
            registers=registers, scan_interval=15,
        )
    return _make


@pytest.fixture
def reg(coordinator_module):
    return coordinator_module.RegisterDef


def run_poll(coord, memory: dict[int, int]):
    reads = []

    async def fake_read(address, count):
        reads.append((address, count))
        return [memory.get(a, 0) for a in range(address, address + count)]

    coord._read_holding = fake_read
    out: dict = {}
    asyncio.run(coord._read_grouped(list(coord._registers), out, fake_read))
    return out, reads


def test_split_32bit_counter(make, reg):
    import_total = reg(name="Grid Import Total", unique_id="imp", address=78, count=2,
                       word_order="low_high", high_address=80, scale=0.1)
    freq = reg(name="Grid Frequency", unique_id="freq", address=79, scale=0.01)
    coord = make([import_total, freq])
    # 0x0001_2345 = 74565 -> 7456.5 kWh; 79 is 50.00 Hz, not part of the counter.
    out, reads = run_poll(coord, {78: 0x2345, 79: 5000, 80: 0x0001})
    assert out["imp"] == pytest.approx(7456.5)
    assert out["freq"] == pytest.approx(50.0)
    assert reads == [(78, 3)]


def test_split_counter_extends_window_on_its_own(make, reg):
    import_total = reg(name="Grid Import Total", unique_id="imp", address=78, count=2,
                       word_order="low_high", high_address=80, scale=0.1)
    out, reads = run_poll(make([import_total]), {78: 10, 80: 0})
    assert reads == [(78, 3)]
    assert out["imp"] == pytest.approx(1.0)


def test_adjacent_32bit_counters_unchanged(make, reg):
    low_high = reg(name="a", unique_id="a", address=516, count=2, word_order="low_high", scale=0.1)
    high_low = reg(name="b", unique_id="b", address=520, count=2, word_order="high_low")
    out, _ = run_poll(make([low_high, high_low]), {516: 0x0010, 517: 0x0001, 520: 0x0001, 521: 0x0002})
    assert out["a"] == pytest.approx(0x00010010 * 0.1)
    assert out["b"] == 0x00010002


def test_signed_and_offset(make, reg):
    power = reg(name="p", unique_id="p", address=190, signed=True)
    temp = reg(name="t", unique_id="t", address=182, scale=0.1, offset=1000)
    out, _ = run_poll(make([power, temp]), {190: 0xFF38, 182: 1250})
    assert out["p"] == -200
    assert out["t"] == pytest.approx(25.0)


@pytest.mark.parametrize(("raw", "expected"), [(0, "off-grid"), (4, "on-grid"), (0xFFFB, "off-grid"), (0xFFFF, "on-grid")])
def test_grid_connection_relay_bit(make, reg, raw, expected):
    import yaml
    from conftest import MAPS

    with open(MAPS / "sun_3ph_hybrid.yaml", encoding="utf-8") as f:
        sensors = yaml.safe_load(f)["sensors"]
    config = next(s for s in sensors if s["unique_id"] == "grid_connection")
    fields = set(reg.__dataclass_fields__)
    register = reg(**{k: v for k, v in config.items() if k in fields})
    out, _ = run_poll(make([register]), {552: raw})
    # The coordinator returns the masked number; sensor.py looks up the text.
    assert config["options"][int(out["grid_connection"])] == expected


def test_single_phase_map_polls_in_few_frames(make, reg):
    import yaml
    from conftest import MAPS

    with open(MAPS / "sun_1ph_hybrid.yaml", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    fields = set(reg.__dataclass_fields__)
    regs = [reg(**{k: v for k, v in s.items() if k in fields}) for s in data["sensors"]]
    out, reads = run_poll(make(regs), {})
    assert len(out) == len(regs)
    assert all(count <= 110 for _, count in reads)
    assert len(reads) <= 6
