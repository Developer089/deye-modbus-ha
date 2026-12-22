"""Minimal read-only client for the Solarman V5 protocol.

The WiFi logger inside the Deye SUN-EVSE chargers does not speak plain Modbus
TCP. On port 8899 it expects a Modbus RTU frame wrapped in a V5 envelope that
carries the logger's serial number:

    A5 | length | control code | sequence | logger serial | payload | sum | 15

Only function code 0x03 (read holding registers) is implemented. There is no
write path on purpose: the charger's registers are not officially documented.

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


class SolarmanV5Error(Exception):
    """The logger answered with something that is not a valid reply."""


class ReadResult:
    """Result of a read, shaped like a pymodbus response."""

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
    payload = _REQUEST_PREFIX + _with_crc(struct.pack(">BBHH", unit, _READ_HOLDING, address, count))
    frame = _HEADER.pack(_START, len(payload), _CONTROL_REQUEST, sequence & 0xFF, serial) + payload
    return frame + bytes((sum(frame[1:]) & 0xFF, _END))


def parse_read_reply(payload: bytes, unit: int, count: int) -> ReadResult:
    """Decode the Modbus RTU reply inside a V5 response payload."""
    rtu = payload[_RESPONSE_PREFIX_LEN:]
    if len(rtu) < 5:
        raise SolarmanV5Error(f"logger returned no Modbus data ({rtu.hex() or 'empty'})")
    is_exception = bool(rtu[1] & 0x80)
    # Some loggers append extra bytes, so the frame's own length counts.
    size = 5 if is_exception else 5 + rtu[2]
    rtu = rtu[:size]
    if len(rtu) < size or crc16(rtu[:-2]) != struct.unpack("<H", rtu[-2:])[0]:
        raise SolarmanV5Error("damaged Modbus frame")
    if rtu[0] != unit or rtu[1] & 0x7F != _READ_HOLDING:
        raise SolarmanV5Error("reply belongs to a different request")
    if is_exception:
        return ReadResult(exception_code=rtu[2])
    if rtu[2] != 2 * count:
        raise SolarmanV5Error(f"expected {count} registers, got {rtu[2] // 2}")
    return ReadResult(list(struct.unpack(f">{count}H", rtu[3:-2])))


class SolarmanV5Client:
    """One TCP connection to a Solarman logger; requests must not overlap."""

    def __init__(self, host: str, port: int, serial: int, timeout: float = 6) -> None:
        self._host, self._port, self._serial, self._timeout = host, port, int(serial), timeout
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._sequence = 0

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
        try:
            if not self.connected:
                await self.connect()
            async with asyncio.timeout(self._timeout):
                self._writer.write(request)
                await self._writer.drain()
                payload = await self._read_reply(self._sequence)
            return parse_read_reply(payload, device_id, count)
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
