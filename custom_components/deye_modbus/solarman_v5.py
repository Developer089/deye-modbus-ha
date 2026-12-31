"""Minimal client for the Solarman V5 protocol.

The WiFi logger inside the Deye SUN-EVSE chargers, and the logger of some
inverters, does not speak plain Modbus TCP. On port 8899 it expects a Modbus RTU frame wrapped in a V5 envelope that
carries the logger's serial number:

    A5 | length | control code | sequence | logger serial | payload | sum | 15

Function code 0x03 reads holding registers. The only write is the charger's
power limit (one register, function code 0x10), and only on a client created
with ``allow_control``: the registers are not officially documented.

The class offers the few methods the coordinator uses of a pymodbus client.
This module must not import Home Assistant: the tests load it on its own.
"""
from __future__ import annotations
import asyncio
import logging
import struct

_LOGGER = logging.getLogger(__name__)

_START, _END = 0xA5, 0x15
_CONTROL_REQUEST = 0x4510
_CONTROL_RESPONSE = 0x1510
_HEADER = struct.Struct("<BHHHI")        # start, payload length, control, sequence, serial
_REQUEST_PREFIX = b"\x02" + bytes(14)    # frame type "inverter", sensor type, three timers
_RESPONSE_PREFIX_LEN = 14                # frame type, status, three timers
_READ_HOLDING = 0x03
_WRITE_MULTIPLE = 0x10

CHARGER_POWER_LIMIT_REGISTER = 18        # W, 0 stops charging


class SolarmanV5Error(Exception):
    """The logger answered with something that is not a valid reply."""


class ReadResult:
    """Result of a request, shaped like a pymodbus response."""

    def __init__(self, registers: list[int] | None = None, exception_code: int | None = None) -> None:
        self.registers = registers or []
        self.exception_code = exception_code

    def isError(self) -> bool:  # noqa: N802 - pymodbus name
        return self.exception_code is not None


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def _with_crc(data: bytes) -> bytes:
    return data + struct.pack("<H", crc16(data))


def build_read_request(serial: int, sequence: int, unit: int, address: int, count: int) -> bytes:
    return _wrap(serial, sequence, struct.pack(">BBHH", unit, _READ_HOLDING, address, count))


def build_write_request(serial: int, sequence: int, unit: int, address: int, value: int) -> bytes:
    """Write one register with function code 0x10; 0x06 times out on some units."""
    return _wrap(serial, sequence, struct.pack(">BBHHBH", unit, _WRITE_MULTIPLE, address, 1, 2, value))


def _wrap(serial: int, sequence: int, modbus: bytes) -> bytes:
    payload = _REQUEST_PREFIX + _with_crc(modbus)
    frame = _HEADER.pack(_START, len(payload), _CONTROL_REQUEST, sequence & 0xFF, serial) + payload
    return frame + bytes((sum(frame[1:]) & 0xFF, _END))


def _unwrap(payload: bytes, unit: int, function: int) -> bytes:
    """Return the checked Modbus RTU reply, without CRC, of a V5 payload."""
    rtu = payload[_RESPONSE_PREFIX_LEN:]
    if len(rtu) < 5:
        raise SolarmanV5Error(f"logger returned no Modbus data ({rtu.hex() or 'empty'})")
    is_exception = bool(rtu[1] & 0x80)
    # Some loggers append extra bytes, so the frame's own length counts.
    size = 5 if is_exception else 8 if rtu[1] == _WRITE_MULTIPLE else 5 + rtu[2]
    rtu = rtu[:size]
    if len(rtu) < size or crc16(rtu[:-2]) != struct.unpack("<H", rtu[-2:])[0]:
        raise SolarmanV5Error("damaged Modbus frame")
    if rtu[0] != unit or rtu[1] & 0x7F != function:
        raise SolarmanV5Error("reply belongs to a different request")
    return rtu[:-2]


def parse_read_reply(payload: bytes, unit: int, count: int) -> ReadResult:
    rtu = _unwrap(payload, unit, _READ_HOLDING)
    if rtu[1] & 0x80:
        return ReadResult(exception_code=rtu[2])
    if rtu[2] != 2 * count:
        raise SolarmanV5Error(f"expected {count} registers, got {rtu[2] // 2}")
    return ReadResult(list(struct.unpack(f">{count}H", rtu[3:])))


def parse_write_reply(payload: bytes, unit: int, address: int) -> ReadResult:
    rtu = _unwrap(payload, unit, _WRITE_MULTIPLE)
    if rtu[1] & 0x80:
        return ReadResult(exception_code=rtu[2])
    if struct.unpack(">HH", rtu[2:]) != (address, 1):
        raise SolarmanV5Error("the logger confirmed a different write")
    return ReadResult()


class SolarmanV5Client:
    """One TCP connection to a Solarman logger; requests must not overlap."""

    def __init__(self, host: str, port: int, serial: int, timeout: float = 6,
                 allow_control: bool = False) -> None:
        self._host, self._port, self._serial, self._timeout = host, port, int(serial), timeout
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._sequence = 0
        self._allow_control = allow_control

    @property
    def connected(self) -> bool:
        # at_eof(): the logger drops idle connections on its side.
        return self._writer is not None and not self._writer.is_closing() and not self._reader.at_eof()

    async def connect(self) -> bool:
        self.close()
        async with asyncio.timeout(self._timeout):
            self._reader, self._writer = await asyncio.open_connection(self._host, self._port)
        return True

    def close(self) -> None:
        if self._writer is not None:
            self._writer.close()
        self._reader = self._writer = None

    async def read_holding_registers(self, address: int, *, count: int = 1, device_id: int = 1) -> ReadResult:
        self._sequence = self._sequence % 0xFF + 1
        request = build_read_request(self._serial, self._sequence, device_id, address, count)
        return parse_read_reply(await self._exchange(request), device_id, count)

    async def write_power_limit(self, watts: int, *, device_id: int) -> ReadResult:
        """Send the charger's power limit once."""
        if not self._allow_control:
            raise PermissionError("experimental charger control is not enabled")
        if not 0 <= watts <= 22000:
            raise ValueError(f"power limit out of range: {watts}")
        self._sequence = self._sequence % 0xFF + 1
        request = build_write_request(
            self._serial, self._sequence, device_id, CHARGER_POWER_LIMIT_REGISTER, watts
        )
        return parse_write_reply(await self._exchange(request), device_id, CHARGER_POWER_LIMIT_REGISTER)

    async def _exchange(self, request: bytes) -> bytes:
        try:
            if not self.connected:
                await self.connect()
            async with asyncio.timeout(self._timeout):
                self._writer.write(request)
                await self._writer.drain()
                return await self._read_reply(self._sequence)
        except BaseException:
            # A late answer must not be taken for the next one: start afresh.
            self.close()
            raise

    async def _read_reply(self, sequence: int) -> bytes:
        while True:
            header = await self._reader.readexactly(_HEADER.size)
            start, length, control, reply_sequence, serial = _HEADER.unpack(header)
            if start != _START:
                raise SolarmanV5Error("not a Solarman V5 frame")
            body = await self._reader.readexactly(length + 2)
            if body[-1] != _END or body[-2] != sum(header[1:] + body[:-2]) & 0xFF:
                raise SolarmanV5Error("damaged V5 frame")
            if control == _CONTROL_RESPONSE and reply_sequence & 0xFF == sequence and serial == self._serial:
                return body[:-2]
            # Loggers also send heartbeats and counters of their own.
            _LOGGER.debug("Skipping V5 frame with control code %#06x", control)
