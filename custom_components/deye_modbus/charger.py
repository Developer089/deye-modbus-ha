"""Experimental control of the Deye SUN-EVSE chargers.

Only one register is ever written: 18, the charging power limit in watts,
where 0 stops charging. It is the only control the community sources
(ha-solarman #1073, evcc #34202, bobantonbob/deye-solarman-evse-local) agree
on. They have no register for a current, so amperes are converted at 230 V.

A command writes at most once, never repeats a write, and is only reported as
successful when the charger reads back the new value. Nothing is written by
polling or at start-up.

This module must not import Home Assistant: the tests load it on its own.
"""
from __future__ import annotations
import asyncio
import logging
from typing import Any

from .solarman_v5 import CHARGER_POWER_LIMIT_REGISTER, SolarmanV5Error

_LOGGER = logging.getLogger(__name__)

NOMINAL_VOLTAGE = 230
MIN_CURRENT = 6             # lowest current AC charging can offer
MAX_POWER = 22000           # W, upper end of register 18
MIN_PHASE_VOLTAGE = 100     # V, below this a phase counts as not connected

_REG_MODE = 21              # high byte: 0 = WiFi, 1 = LoRa
_REG_GRID_VOLTAGE = 41      # L1-L3, 0.1 V
_FIRST, _COUNT = CHARGER_POWER_LIMIT_REGISTER, _REG_GRID_VOLTAGE + 3 - CHARGER_POWER_LIMIT_REGISTER
_VERIFY_DELAYS = (0.5, 1.5, 3)

_READ_ERRORS = (OSError, EOFError, SolarmanV5Error)  # includes timeouts


class ChargerControlError(Exception):
    """The command was refused or could not be confirmed."""


class ChargerControl:
    """Start/stop and current limit of one charger."""

    def __init__(self, coordinator: Any, max_current: int, phases: int, verify_delays=_VERIFY_DELAYS) -> None:
        self._coordinator = coordinator
        self.min_current = MIN_CURRENT
        self.max_current = int(max_current)
        self.phases = int(phases)
        self._verify_delays = verify_delays
        # Used when charging is started; the lowest value until one is known.
        self._current = MIN_CURRENT
        self._enabled: bool | None = None

    @property
    def enabled(self) -> bool | None:
        """Whether the charger may charge (power limit above zero)."""
        return self._enabled

    @property
    def current(self) -> int:
        return self._current

    def power_for(self, amps: int) -> int:
        return min(amps * NOMINAL_VOLTAGE * self.phases, MAX_POWER)

    def observe(self, power_limit: float | None) -> None:
        """Take over the power limit from a poll. Never writes."""
        if power_limit is None:
            return
        self._enabled = power_limit > 0
        if self._enabled:
            amps = round(power_limit / (NOMINAL_VOLTAGE * self.phases))
            self._current = max(self.min_current, min(self.max_current, amps))

    async def set_current(self, amps: float) -> None:
        """Set the current. While charging is stopped it is only remembered."""
        if amps != amps or not self.min_current <= amps <= self.max_current:
            raise ChargerControlError(f"Current must be {self.min_current}-{self.max_current} A, got {amps}")
        amps = int(amps)  # never round up
        async with self._coordinator.request_lock:
            limit = await self._read_state()
            if limit > 0 and limit != self.power_for(amps):
                await self._write(self.power_for(amps))
            self._current = amps

    async def start(self) -> None:
        async with self._coordinator.request_lock:
            if await self._read_state() == 0:
                await self._write(self.power_for(self._current))
            self._enabled = True

    async def stop(self) -> None:
        async with self._coordinator.request_lock:
            limit = await self._read_state(check_phases=False)
            self.observe(limit)  # keep the current for the next start
            if limit > 0:
                await self._write(0)
            self._enabled = False

    async def _read_state(self, check_phases: bool = True) -> int:
        """Return the present power limit; refuse if a write would be unsafe."""
        try:
            client = await self._coordinator.async_client()
            reply = await client.read_holding_registers(_FIRST, count=_COUNT, device_id=self._coordinator.unit_id)
        except Exception as err:  # noqa: BLE001
            raise ChargerControlError(f"The charger did not answer, nothing was written: {err!r}") from err
        if reply.isError():
            raise ChargerControlError("The charger rejected the read, nothing was written")
        registers = reply.registers
        if registers[_REG_MODE - _FIRST] >> 8:
            raise ChargerControlError(
                "The charger is in LoRa mode, where the inverter sets the limit. "
                "Switch it to WiFi mode first; nothing was written"
            )
        if check_phases and self.phases == 3:
            voltages = [v / 10 for v in registers[_REG_GRID_VOLTAGE - _FIRST:]]
            if min(voltages) < MIN_PHASE_VOLTAGE:
                raise ChargerControlError(
                    f"The options say three phases, but the charger measures {voltages} V; nothing was written"
                )
        return registers[0]

    async def _write(self, power: int) -> None:
        """Write once, then read back until the charger shows the value."""
        client = await self._coordinator.async_client()
        unit = self._coordinator.unit_id
        try:
            reply = await client.write_power_limit(power, device_id=unit)
        except _READ_ERRORS as err:
            # The answer got lost, the write may still have worked: check it.
            _LOGGER.debug("No valid answer to the power limit write: %r", err)
        else:
            if reply.isError():
                raise ChargerControlError(f"The charger rejected the power limit of {power} W")
        actual = None
        for delay in self._verify_delays:
            await asyncio.sleep(delay)
            try:
                reply = await client.read_holding_registers(CHARGER_POWER_LIMIT_REGISTER, count=1, device_id=unit)
            except _READ_ERRORS as err:
                _LOGGER.debug("Reading the power limit back failed: %r", err)
                continue
            if not reply.isError():
                actual = reply.registers[0]
                if actual == power:
                    return
        raise ChargerControlError(
            f"The charger did not confirm the power limit of {power} W "
            f"(it shows {'nothing' if actual is None else f'{actual} W'}); check the charger"
        )
