"""Deye SUN-EVSE charger: register map, Solarman V5 client and polling."""
from __future__ import annotations

import asyncio
import struct

import pytest
import yaml

from conftest import MAPS

SERIAL = 1234567890  # made up
UNIT = 162
MAP = yaml.safe_load((MAPS / "sun_evse.yaml").read_text(encoding="utf-8"))
SENSORS = {s["unique_id"]: s for s in MAP["sensors"]}

# A charging session: 3 x 16 A at 230 V.
MEMORY = {
    0: 0x0904, 18: 11000, 21: 0x0100, 29: (75 << 8) | 72, 34: 298, 35: 123,
    38: 368, 39: 367, 40: 366, 41: 2301, 42: 2302, 43: 2303, 44: 2300, 45: 2299, 46: 2298,
    47: 160, 48: 159, 49: 158, 54: 0, 56: 22000, 57: 0x01A0,
}


# ------------------------------------------------------------------- the map
def test_map_is_read_only():
    assert MAP["controls"] == []
    assert all(s.get("register_type", "holding") == "holding" for s in MAP["sensors"])


def test_charger_models(models):
    chargers = {k for k in models.MODELS if models.is_charger(k)}
    assert chargers == {"sun_evse11k01", "sun_evse22k01"}
    assert set(models.model_options(like="sun_evse22k01")) == chargers
    assert not chargers & set(models.model_options(like="sun12k_sg05lp3"))
    assert set(models.model_options()) == set(models.MODELS)


# ---------------------------------------------------------------- the client
class FakeLogger:
    """Answers V5 read requests from ``MEMORY`` like the charger's logger."""

    def __init__(self, v5, unit=UNIT, noise=b"", tail=b"", drop_after=None):
        self.v5, self.unit, self.noise, self.tail, self.drop_after = v5, unit, noise, tail, drop_after
        self.requests, self.connections = [], 0

    def reply(self, sequence, rtu, serial=SERIAL, control=0x1510):
        payload = b"\x02\x01" + bytes(12) + rtu + self.tail
        frame = struct.pack("<BHHBBI", 0xA5, len(payload), control, sequence, 0x77, serial) + payload
        return frame + bytes((sum(frame[1:]) & 0xFF, 0x15))

    async def handle(self, reader, writer):
        self.connections += 1
        served = 0
        try:
            while True:
                header = await reader.readexactly(11)
                body = await reader.readexactly(struct.unpack("<H", header[1:3])[0] + 2)
                assert struct.unpack("<I", header[7:11])[0] == SERIAL
                unit, function, address, count = struct.unpack(">BBHH", body[15:21])
                self.requests.append((unit, function, address, count))
                if unit != self.unit:
                    continue  # stays silent, like the real one
                values = [MEMORY.get(a, 0) for a in range(address, address + count)]
                rtu = struct.pack(f">BBB{count}H", unit, function, 2 * count, *values)
                writer.write(self.noise + self.reply(header[5], rtu + struct.pack("<H", self.v5.crc16(rtu))))
                await writer.drain()
                served += 1
                if served == self.drop_after:
                    break
        except asyncio.IncompleteReadError:
            pass
        finally:
            writer.close()


def with_logger(logger, action):
    async def run():
        server = await asyncio.start_server(logger.handle, "127.0.0.1", 0)
        try:
            return await action(server.sockets[0].getsockname()[1])
        finally:
            server.close()
    return asyncio.run(run())


def test_request_frame(solarman_v5):
    """Byte layout as seen in public traces of a real SUN-EVSE, made-up serial."""
    frame = solarman_v5.build_read_request(SERIAL, 0xFA, UNIT, 18, 1)
    assert frame.hex() == (
        "a5" "1700" "1045" "fa00" "d2029649" "02" + "00" * 14 + "a203001200013c9c" + frame[-2:].hex()
    )
    assert frame[-2] == sum(frame[1:-2]) & 0xFF and frame[-1] == 0x15


def test_client_reads_and_skips_foreign_frames(solarman_v5):
    probe = FakeLogger(solarman_v5)
    noise = probe.reply(1, b"", control=0x4710) + probe.reply(99, b"\x00" * 7)
    logger = FakeLogger(solarman_v5, noise=noise, tail=b"\x00\x00")

    async def action(port):
        client = solarman_v5.SolarmanV5Client("127.0.0.1", port, SERIAL, timeout=2)
        first = await client.read_holding_registers(18, count=1, device_id=UNIT)
        second = await client.read_holding_registers(38, count=3, device_id=UNIT)
        client.close()
        return first.registers, second.registers

    assert with_logger(logger, action) == ([11000], [368, 367, 366])
    assert logger.connections == 1
    assert {function for _, function, _, _ in logger.requests} == {3}


def test_client_reconnects_after_the_logger_hangs_up(solarman_v5):
    logger = FakeLogger(solarman_v5, drop_after=1)

    async def action(port):
        client = solarman_v5.SolarmanV5Client("127.0.0.1", port, SERIAL, timeout=2)
        for _ in range(2):
            assert (await client.read_holding_registers(34, count=1, device_id=UNIT)).registers == [298]
            await asyncio.sleep(0.05)
            assert not client.connected
        client.close()

    with_logger(logger, action)
    assert logger.connections == 2


def test_client_times_out_and_drops_the_connection(solarman_v5):
    async def action(port):
        client = solarman_v5.SolarmanV5Client("127.0.0.1", port, SERIAL, timeout=0.2)
        with pytest.raises(TimeoutError):
            await client.read_holding_registers(0, count=1, device_id=3)
        assert not client.connected

    with_logger(FakeLogger(solarman_v5), action)


def test_replies_without_valid_modbus_data(solarman_v5):
    prefix = bytes(14)
    # "05 00" instead of a Modbus frame was seen on a real charger.
    with pytest.raises(solarman_v5.SolarmanV5Error):
        solarman_v5.parse_read_reply(prefix + b"\x05\x00", UNIT, 1)
    with pytest.raises(solarman_v5.SolarmanV5Error):
        solarman_v5.parse_read_reply(prefix + bytes.fromhex("a2030203e80000"), UNIT, 1)
    exception = bytes((UNIT, 0x83, 2))
    exception += struct.pack("<H", solarman_v5.crc16(exception))
    assert solarman_v5.parse_read_reply(prefix + exception, UNIT, 1).isError()


def test_only_the_power_limit_can_be_written(solarman_v5):
    """No generic register write; see test_evse_control.py for the opt-in."""
    assert [name for name in dir(solarman_v5.SolarmanV5Client) if "write_" in name] == ["write_power_limit"]


# -------------------------------------------------------------- whole polling
def test_poll_decodes_the_map(coordinator_module, solarman_v5):
    fields = coordinator_module.RegisterDef.__dataclass_fields__
    registers = [coordinator_module.RegisterDef(**{k: v for k, v in s.items() if k in fields}) for s in MAP["sensors"]]

    async def action(port):
        coord = coordinator_module.DeyeModbusCoordinator(
            hass=None, host="127.0.0.1", port=port, unit_id=UNIT, registers=registers,
            scan_interval=15, transport="solarman_v5", logger_serial=SERIAL,
        )
        data = await coord._async_update_data()
        await coord.async_close()
        return data

    data = with_logger(FakeLogger(solarman_v5), action)
    assert data["evse_power"] == 11010
    assert [data[f"evse_power_l{n}"] for n in (1, 2, 3)] == [3680, 3670, 3660]
    assert data["evse_current_l1"] == pytest.approx(16.0)
    assert data["evse_voltage_l3"] == pytest.approx(229.8)
    assert data["evse_energy_total"] == 298
    assert data["evse_energy_today"] == pytest.approx(12.3)
    assert data["evse_power_limit"] == 11000
    assert data["evse_relay_temperature_1"] == 22
    assert data["evse_relay_temperature_2"] == 25
    options = {uid: SENSORS[uid]["options"][int(data[uid])] for uid in SENSORS if "options" in SENSORS[uid]}
    assert options == {
        "evse_state": "Charging", "evse_communication_mode": "LoRa", "evse_start_mode": "Plug & Play",
        "evse_device_type": "EV Charger", "evse_fault": "OK",
    }
