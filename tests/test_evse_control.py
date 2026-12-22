"""Experimental charger control: what is written, and above all what is not."""
from __future__ import annotations

import asyncio
import struct

import pytest

SERIAL = 1234567890  # made up
UNIT = 162


class FakeCharger:
    """In-memory client: registers plus a log of every write."""

    def __init__(self, v5, limit=0, mode=0, voltages=(2300, 2300, 2300)):
        self.v5 = v5
        self.registers = {18: limit, 21: mode, 41: voltages[0], 42: voltages[1], 43: voltages[2]}
        self.writes = []
        self.on_write = None      # raise or return a result instead of the normal reply
        self.stored = True        # whether a write reaches the register
        self.read_error = None

    async def read_holding_registers(self, address, *, count=1, device_id=1):
        assert device_id == UNIT
        if self.read_error:
            raise self.read_error
        return self.v5.ReadResult([self.registers.get(a, 0) for a in range(address, address + count)])

    async def write_power_limit(self, watts, *, device_id):
        assert device_id == UNIT
        self.writes.append(watts)
        if self.stored:
            self.registers[18] = watts
        if self.on_write:
            return self.on_write()
        return self.v5.ReadResult()


class FakeCoordinator:
    unit_id = UNIT

    def __init__(self, client):
        self.client, self.request_lock = client, asyncio.Lock()

    async def async_client(self):
        assert self.request_lock.locked()
        return self.client


@pytest.fixture
def make(charger, solarman_v5):
    def _make(max_current=32, phases=3, **kwargs):
        client = FakeCharger(solarman_v5, **kwargs)
        control = charger.ChargerControl(FakeCoordinator(client), max_current, phases, verify_delays=(0, 0, 0))
        control.observe(client.registers[18])
        return control, client
    return _make


def refused(charger, coroutine, match):
    with pytest.raises(charger.ChargerControlError, match=match):
        asyncio.run(coroutine)


# ------------------------------------------------------------ normal operation
def test_stop_and_start_restore_the_current(make):
    control, client = make(limit=11040)

    async def run():
        await control.stop()
        assert control.enabled is False
        await control.start()

    asyncio.run(run())
    assert client.writes == [0, 11040]
    assert (control.enabled, control.current) == (True, 16)


def test_first_start_uses_the_lowest_current(make):
    control, client = make(limit=0)
    asyncio.run(control.start())
    assert client.writes == [6 * 230 * 3]


def test_current_while_stopped_is_only_remembered(make):
    control, client = make(limit=0)
    asyncio.run(control.set_current(10))
    assert client.writes == [] and control.enabled is False
    asyncio.run(control.start())
    assert client.writes == [6900]


def test_nothing_is_written_when_nothing_changes(make):
    control, client = make(limit=6900)
    asyncio.run(control.start())
    asyncio.run(control.set_current(10))
    assert client.writes == []
    control, client = make(limit=0)
    asyncio.run(control.stop())
    assert client.writes == []


def test_polling_never_writes(make):
    control, client = make(limit=6900)
    for limit in (6900, 0, 22000, None, 100):
        control.observe(limit)
    assert client.writes == []


# --------------------------------------------------------------------- limits
@pytest.mark.parametrize("amps", [-1, 0, 5, 5.9, 17, 1000, float("nan"), float("inf")])
def test_current_outside_the_limits_is_refused(make, charger, amps):
    control, client = make(max_current=16, limit=6900)
    refused(charger, control.set_current(amps), "6-16 A")
    assert client.writes == [] and control.current == 10


@pytest.mark.parametrize(
    "max_current, phases, amps, watts",
    [(16, 3, 6, 4140), (16, 3, 16, 11040), (32, 3, 32, 22000), (32, 1, 6, 1380), (32, 1, 32, 7360), (32, 3, 10.9, 6900)],
)
def test_conversion_to_watts(make, max_current, phases, amps, watts):
    control, client = make(max_current=max_current, phases=phases, limit=5000)
    asyncio.run(control.set_current(amps))
    assert client.writes == [watts]


def test_polled_limit_is_clamped_to_the_model(make):
    control, client = make(max_current=16, limit=22000)
    assert control.current == 16
    asyncio.run(control.stop())
    asyncio.run(control.start())
    assert client.writes == [0, 11040]


def test_limits_of_the_models(models):
    assert models.get_model("sun_evse11k01")["max_current"] == 16
    assert models.get_model("sun_evse22k01")["max_current"] == 32
    assert models.charger_phases("sun_evse11k01", "1") == 3  # three-phase only
    assert models.charger_phases("sun_evse22k01", "1") == 1
    assert models.charger_phases("sun_evse22k01", None) == 3


# ------------------------------------------------------------- refused commands
def test_lora_mode_is_refused(make, charger):
    for command in ("start", "stop"):
        control, client = make(limit=6900 if command == "stop" else 0, mode=0x0100)
        refused(charger, getattr(control, command)(), "LoRa")
        assert client.writes == []


def test_three_phases_on_a_single_phase_supply(make, charger):
    control, client = make(limit=6900, voltages=(2300, 0, 0))
    refused(charger, control.set_current(16), "three phases")
    assert client.writes == []
    asyncio.run(control.stop())  # stopping must always be possible
    assert client.writes == [0]


def test_no_write_without_a_successful_read(make, charger):
    control, client = make(limit=6900)
    client.read_error = TimeoutError()
    refused(charger, control.stop(), "nothing was written")
    assert client.writes == []


# --------------------------------------------------------------- verification
def test_lost_answer_is_checked_not_repeated(make):
    control, client = make(limit=6900)

    def lost():
        raise TimeoutError

    client.on_write = lost
    asyncio.run(control.stop())
    assert client.writes == [0] and control.enabled is False


def test_unconfirmed_write_is_an_error_and_not_repeated(make, charger):
    control, client = make(limit=6900)
    client.stored = False
    refused(charger, control.stop(), "did not confirm")
    assert client.writes == [0] and control.enabled is True
    refused(charger, control.set_current(16), "did not confirm")
    assert client.writes == [0, 11040] and control.current == 10


def test_rejected_write(make, charger, solarman_v5):
    control, client = make(limit=6900)
    client.stored, client.on_write = False, lambda: solarman_v5.ReadResult(exception_code=2)
    refused(charger, control.stop(), "rejected")
    assert client.writes == [0]


# ------------------------------------------------------------- the real client
def test_write_frame(solarman_v5):
    frame = solarman_v5.build_write_request(SERIAL, 1, UNIT, 18, 6900)
    modbus = frame[26:-2]
    assert modbus[:-2].hex() == "a210" "0012" "0001" "02" "1af4"
    assert struct.unpack("<H", modbus[-2:])[0] == solarman_v5.crc16(modbus[:-2])


def test_write_reply(solarman_v5):
    def reply(body):
        return bytes(14) + body + struct.pack("<H", solarman_v5.crc16(body))

    assert not solarman_v5.parse_write_reply(reply(bytes.fromhex("a21000120001")), UNIT, 18).isError()
    assert solarman_v5.parse_write_reply(reply(bytes.fromhex("a29002")), UNIT, 18).isError()
    for bad in ("a21000130001", "a20300120001"):
        with pytest.raises(solarman_v5.SolarmanV5Error):
            solarman_v5.parse_write_reply(reply(bytes.fromhex(bad)), UNIT, 18)


def test_client_refuses_writes_without_opt_in(solarman_v5, coordinator_module):
    async def connect():
        raise AssertionError("must not even connect")

    def client(**kwargs):
        c = solarman_v5.SolarmanV5Client("127.0.0.1", 1, SERIAL, **kwargs)
        c.connect = connect
        return c

    with pytest.raises(PermissionError):
        asyncio.run(client().write_power_limit(0, device_id=UNIT))
    for watts in (-1, 22001):
        with pytest.raises(ValueError):
            asyncio.run(client(allow_control=True).write_power_limit(watts, device_id=UNIT))

    coordinator = coordinator_module.DeyeModbusCoordinator(
        hass=None, host="127.0.0.1", port=1, unit_id=UNIT, registers=[], scan_interval=15,
        transport="solarman_v5", logger_serial=SERIAL,
    )
    with pytest.raises(PermissionError):
        asyncio.run(coordinator._build_client().write_power_limit(0, device_id=UNIT))
