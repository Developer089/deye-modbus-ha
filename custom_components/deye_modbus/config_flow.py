"""Config and options flow for the Deye Modbus integration."""
from __future__ import annotations
from typing import Any
import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    SelectOptionDict,
)

from .const import (
    DOMAIN, CONF_UNIT_ID, CONF_SCAN_INTERVAL, CONF_MODEL,
    DEFAULT_SCAN_SECONDS, DEFAULT_PORT, DEFAULT_UNIT_ID,
    CONF_TRANSPORT, DEFAULT_TRANSPORT, TRANSPORTS, TRANSPORT_SOLARMAN_V5,
    CONF_BAUDRATE, DEFAULT_BAUDRATE, CONF_BYTESIZE, DEFAULT_BYTESIZE,
    CONF_PARITY, DEFAULT_PARITY, CONF_STOPBITS, DEFAULT_STOPBITS,
    CONF_ADDR_OFFSET, DEFAULT_ADDR_OFFSET, MIN_SCAN_SECONDS, MAX_SCAN_SECONDS,
    CONF_WRITE_MODE, DEFAULT_WRITE_MODE, WRITE_MODES,
    CONF_EXPERIMENTAL_CONTROL, CONF_CHARGER_PHASES,
    CONF_LOGGER_SERIAL, CHARGER_UNIT_IDS, CHARGER_DEVICE_TYPE,
    CONF_RATED_POWER, MIN_RATED_POWER, MAX_RATED_POWER,
    CONF_REMOTE_POWER_UNIT, DEFAULT_REMOTE_POWER_UNIT, REMOTE_POWER_UNITS, REMOTE_POWER_UNIT_WATT,
    CONF_WATT_STEP_POLICY, DEFAULT_WATT_STEP_POLICY, WATT_STEP_POLICIES,
)
from .models import (
    MODELS, model_options, charger_phases, get_model,
    has_remote_power, is_charger, rated_power, DEFAULT_MODEL,
)
from .solarman_v5 import SolarmanV5Client, SolarmanV5Error

_LOGGER = logging.getLogger(__name__)

_LOGGER_SERIAL = vol.All(vol.Coerce(int), vol.Range(min=1, max=0xFFFFFFFF))


def _model_selector(like: str | None = None) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[
                SelectOptionDict(value=key, label=label)
                for key, label in model_options(like).items()
            ],
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _user_schema() -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_MODEL, default=DEFAULT_MODEL): _model_selector(),
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): int,
        vol.Optional(CONF_TRANSPORT, default=DEFAULT_TRANSPORT): vol.In(TRANSPORTS),
        vol.Optional(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): int,
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_SECONDS): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_SCAN_SECONDS, max=MAX_SCAN_SECONDS)
        ),
    })


async def _find_charger(host: str, port: int, serial: int) -> int | None:
    """Return the Modbus ID the charger answers on, or None."""
    client = SolarmanV5Client(host, port, serial, timeout=5)
    try:
        for unit_id in CHARGER_UNIT_IDS:
            try:
                reply = await client.read_holding_registers(0, count=1, device_id=unit_id)
            except (OSError, EOFError, SolarmanV5Error) as err:  # includes timeouts
                _LOGGER.debug("No charger on Modbus ID %s: %r", unit_id, err)
                continue
            if reply.isError():
                continue
            if reply.registers[0] != CHARGER_DEVICE_TYPE:
                _LOGGER.warning("Unexpected device type %#06x, expected %#06x",
                                reply.registers[0], CHARGER_DEVICE_TYPE)
            return unit_id
        return None
    finally:
        client.close()


async def _inverter_answers(host: str, port: int, serial: int, unit_id: int) -> bool:
    """Whether the inverter can be read through its Solarman V5 logger."""
    client = SolarmanV5Client(host, port, serial, timeout=5)
    try:
        reply = await client.read_holding_registers(0, count=1, device_id=unit_id)
    except (OSError, EOFError, SolarmanV5Error) as err:  # includes timeouts
        _LOGGER.debug("No inverter on Modbus ID %s: %r", unit_id, err)
        return False
    finally:
        client.close()
    return not reply.isError()


class DeyeModbusConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._user_input: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            if is_charger(user_input.get(CONF_MODEL)):
                self._user_input = user_input
                return await self.async_step_charger()
            if user_input.get(CONF_TRANSPORT) == TRANSPORT_SOLARMAN_V5:
                self._user_input = user_input
                return await self.async_step_logger()
            return await self._async_create(user_input)
        return self.async_show_form(
            step_id="user", data_schema=_user_schema(), errors=errors
        )

    async def async_step_charger(self, user_input: dict[str, Any] | None = None):
        """Ask for the logger's serial number and find the charger's Modbus ID."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**self._user_input, **user_input}
            unit_id = await _find_charger(
                data[CONF_HOST], data.get(CONF_PORT, DEFAULT_PORT), data[CONF_LOGGER_SERIAL]
            )
            if unit_id is not None:
                return await self._async_create({**data, CONF_UNIT_ID: unit_id})
            errors["base"] = "cannot_connect"
        schema = vol.Schema({vol.Required(CONF_LOGGER_SERIAL): _LOGGER_SERIAL})
        return self.async_show_form(
            step_id="charger", data_schema=self.add_suggested_values_to_schema(schema, user_input), errors=errors
        )

    async def async_step_logger(self, user_input: dict[str, Any] | None = None):
        """Ask for the serial number of the inverter's Solarman V5 logger."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**self._user_input, **user_input}
            if await _inverter_answers(
                data[CONF_HOST], data.get(CONF_PORT, DEFAULT_PORT), data[CONF_LOGGER_SERIAL],
                data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID),
            ):
                return await self._async_create(data)
            errors["base"] = "inverter_no_answer"
        schema = vol.Schema({vol.Required(CONF_LOGGER_SERIAL): _LOGGER_SERIAL})
        return self.async_show_form(
            step_id="logger", data_schema=self.add_suggested_values_to_schema(schema, user_input), errors=errors
        )

    async def _async_create(self, user_input: dict[str, Any]):
        host = user_input[CONF_HOST]
        unique = f"{host}:{user_input.get(CONF_PORT, DEFAULT_PORT)}:{user_input.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)}"
        await self.async_set_unique_id(unique)
        self._abort_if_unique_id_configured()
        model = get_model(user_input.get(CONF_MODEL))
        title = f"Deye {model['model']} @ {host}"
        return self.async_create_entry(title=title, data=user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return DeyeModbusOptionsFlow(config_entry)


def _lacks_rated_power(options: dict[str, Any]) -> bool:
    """Watts were chosen for a model whose rated power is not known."""
    model = options.get(CONF_MODEL)
    return (
        options.get(CONF_REMOTE_POWER_UNIT) == REMOTE_POWER_UNIT_WATT
        and has_remote_power(model)
        and rated_power(model, options.get(CONF_RATED_POWER)) is None
    )


class DeyeModbusOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry
        self._pending_model: str | None = None

    def _entry_default(self, key: str, fallback: Any) -> Any:
        options = self.config_entry.options or {}
        data = self.config_entry.data or {}
        return options.get(key, data.get(key, fallback))

    def _entry_int_default(self, key: str, fallback: int) -> int:
        value = self._entry_default(key, fallback)
        if value is None or str(value).strip() == "":
            return fallback
        try:
            return int(value)
        except (TypeError, ValueError):
            return fallback

    def _remote_power_schema(
        self, model: str, clear_configured_rated_power: bool = False
    ) -> dict[Any, Any]:
        unit = self._entry_default(CONF_REMOTE_POWER_UNIT, DEFAULT_REMOTE_POWER_UNIT)
        if unit not in REMOTE_POWER_UNITS:
            unit = DEFAULT_REMOTE_POWER_UNIT
        step_policy = self._entry_default(CONF_WATT_STEP_POLICY, None)
        if step_policy not in WATT_STEP_POLICIES:
            step_policy = DEFAULT_WATT_STEP_POLICY
        model_rated_power = get_model(model).get("rated_power")
        suggested_rated_power = model_rated_power
        if suggested_rated_power is None and not clear_configured_rated_power:
            suggested_rated_power = self._entry_default(CONF_RATED_POWER, None)
        return {
            vol.Optional(CONF_REMOTE_POWER_UNIT, default=unit): SelectSelector(
                SelectSelectorConfig(
                    translation_key="remote_power_unit",
                    options=list(REMOTE_POWER_UNITS),
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(CONF_WATT_STEP_POLICY, default=step_policy): SelectSelector(
                SelectSelectorConfig(
                    translation_key="watt_step_policy",
                    options=list(WATT_STEP_POLICIES),
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            # No default: a guessed rated power would scale the setpoints wrongly.
            vol.Optional(
                CONF_RATED_POWER,
                description={"suggested_value": suggested_rated_power},
            ): vol.All(vol.Coerce(int), vol.Range(min=MIN_RATED_POWER, max=MAX_RATED_POWER)),
        }

    def _options_schema(
        self, model: str | None = None, clear_configured_rated_power: bool = False
    ) -> vol.Schema:
        transport = str(self._entry_default(CONF_TRANSPORT, DEFAULT_TRANSPORT)).lower()
        if transport not in TRANSPORTS:
            transport = DEFAULT_TRANSPORT
        parity = str(self._entry_default(CONF_PARITY, DEFAULT_PARITY)).upper()
        if parity not in {"N", "E", "O"}:
            parity = DEFAULT_PARITY
        write_mode = str(self._entry_default(CONF_WRITE_MODE, DEFAULT_WRITE_MODE)).lower()
        if write_mode not in WRITE_MODES:
            write_mode = DEFAULT_WRITE_MODE
        model = str(model or self._entry_default(CONF_MODEL, DEFAULT_MODEL))
        if model not in MODELS:
            model = DEFAULT_MODEL
        common = {
            vol.Optional(CONF_MODEL, default=model): _model_selector(like=model),
            vol.Optional(CONF_SCAN_INTERVAL, default=self._entry_int_default(CONF_SCAN_INTERVAL, DEFAULT_SCAN_SECONDS)): vol.All(
                vol.Coerce(int), vol.Range(min=MIN_SCAN_SECONDS, max=MAX_SCAN_SECONDS)
            ),
        }
        if is_charger(model):
            return vol.Schema({
                **common,
                vol.Optional(
                    CONF_EXPERIMENTAL_CONTROL,
                    default=self._entry_default(CONF_EXPERIMENTAL_CONTROL, False) is True,
                ): bool,
                vol.Optional(
                    CONF_CHARGER_PHASES,
                    default=str(charger_phases(model, self._entry_default(CONF_CHARGER_PHASES, None))),
                ): vol.In(["3", "1"]),
            })
        return vol.Schema({
            **common,
            **(
                self._remote_power_schema(model, clear_configured_rated_power)
                if has_remote_power(model)
                else {}
            ),
            vol.Optional(CONF_TRANSPORT, default=transport): vol.In(TRANSPORTS),
            vol.Optional(
                CONF_LOGGER_SERIAL,
                description={"suggested_value": self._entry_default(CONF_LOGGER_SERIAL, None)},
            ): _LOGGER_SERIAL,
            vol.Optional(CONF_WRITE_MODE, default=write_mode): vol.In(WRITE_MODES),
            vol.Optional(CONF_ADDR_OFFSET, default=self._entry_int_default(CONF_ADDR_OFFSET, DEFAULT_ADDR_OFFSET)): vol.Coerce(int),
            vol.Optional(CONF_BAUDRATE, default=self._entry_int_default(CONF_BAUDRATE, DEFAULT_BAUDRATE)): vol.Coerce(int),
            vol.Optional(CONF_BYTESIZE, default=self._entry_int_default(CONF_BYTESIZE, DEFAULT_BYTESIZE)): vol.Coerce(int),
            vol.Optional(CONF_PARITY, default=parity): vol.In(["N", "E", "O"]),
            vol.Optional(CONF_STOPBITS, default=self._entry_int_default(CONF_STOPBITS, DEFAULT_STOPBITS)): vol.Coerce(int),
        })

    async def async_step_init(self, user_input=None):
        # Chargers get a form of their own with the warning about control.
        if is_charger(self._entry_default(CONF_MODEL, DEFAULT_MODEL)):
            return await self.async_step_charger()
        return await self._async_step_options("init", user_input)

    async def async_step_charger(self, user_input=None):
        return await self._async_step_options("charger", user_input)

    async def _async_step_options(self, step_id: str, user_input):
        errors: dict[str, str] = {}
        entry_model = str(self._entry_default(CONF_MODEL, DEFAULT_MODEL))
        model = entry_model
        if user_input is not None:
            model = str(user_input.get(CONF_MODEL, model))
            previous_model = self._pending_model or entry_model
            model_changed_from_entry = model != entry_model
            model_rated_power = get_model(model).get("rated_power")
            user_input = dict(user_input)
            if model_rated_power is not None:
                user_input[CONF_RATED_POWER] = model_rated_power
            elif not has_remote_power(model):
                # The form still had the previous model's remote power fields.
                user_input.pop(CONF_REMOTE_POWER_UNIT, None)
                user_input.pop(CONF_RATED_POWER, None)
            elif model != previous_model:
                # Drop the value prefilled for the previous model, but keep one
                # the user entered together with the new model.
                prefilled = rated_power(previous_model, self._entry_default(CONF_RATED_POWER, None))
                if user_input.get(CONF_RATED_POWER) == prefilled:
                    user_input.pop(CONF_RATED_POWER, None)
            self._pending_model = model
            try:
                user_input = self._options_schema(
                    model, clear_configured_rated_power=model_changed_from_entry
                )(user_input)
            except vol.Invalid:
                errors["base"] = "invalid_input"
            else:
                if (
                    user_input.get(CONF_TRANSPORT) == TRANSPORT_SOLARMAN_V5
                    and not user_input.get(CONF_LOGGER_SERIAL)
                ):
                    errors["base"] = "logger_serial_required"
                elif _lacks_rated_power(user_input):
                    errors["base"] = "rated_power_required"
                else:
                    if (
                        model_changed_from_entry
                        and model_rated_power is None
                        and has_remote_power(model)
                    ):
                        user_input.setdefault(CONF_RATED_POWER, None)
                    return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                self._options_schema(
                    model,
                    clear_configured_rated_power=(
                        user_input is not None
                        and model != entry_model
                    ),
                ),
                user_input,
            ),
            errors=errors,
        )
