"""Actions that write raw holding registers of an inverter.

They are registered once for the integration and only administrators can call
them. Each call names the config entry of the inverter it is meant for.
"""
from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.service import async_register_admin_service

from .const import DOMAIN
from .coordinator import DeyeModbusCoordinator
from .models import is_charger

_LOGGER = logging.getLogger(__name__)

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_ADDRESS = "address"
ATTR_VALUE = "value"
ATTR_VALUES = "values"
ATTR_WORD_ORDER = "word_order"

MAX_ADDRESS = 0xFFFF
# Modbus limit for one "Write Multiple Registers" request (FC16).
MAX_REGISTERS = 123


def _uint(maximum: int) -> vol.All:
    return vol.All(vol.Coerce(int), vol.Range(min=0, max=maximum))


def _fits_address_space(data: dict) -> dict:
    if data[ATTR_ADDRESS] + len(data[ATTR_VALUES]) - 1 > MAX_ADDRESS:
        raise vol.Invalid(f"the values reach past register {MAX_ADDRESS}")
    return data


WRITE_REGISTER_SCHEMA = vol.Schema({
    vol.Required(ATTR_CONFIG_ENTRY_ID): str,
    vol.Required(ATTR_ADDRESS): _uint(MAX_ADDRESS),
    vol.Required(ATTR_VALUE): _uint(0xFFFF),
})
WRITE_REGISTERS_SCHEMA = vol.Schema(vol.All(
    {
        vol.Required(ATTR_CONFIG_ENTRY_ID): str,
        vol.Required(ATTR_ADDRESS): _uint(MAX_ADDRESS),
        vol.Required(ATTR_VALUES): vol.All([_uint(0xFFFF)], vol.Length(min=1, max=MAX_REGISTERS)),
    },
    _fits_address_space,
))
WRITE_U32_SCHEMA = vol.Schema({
    vol.Required(ATTR_CONFIG_ENTRY_ID): str,
    vol.Required(ATTR_ADDRESS): _uint(MAX_ADDRESS - 1),
    vol.Required(ATTR_VALUE): _uint(0xFFFFFFFF),
    vol.Optional(ATTR_WORD_ORDER, default="high_low"): vol.In(["high_low", "low_high"]),
})


def _coordinator(hass: HomeAssistant, call: ServiceCall) -> DeyeModbusCoordinator:
    """Return the coordinator of the loaded inverter the call is meant for."""
    entry_id = call.data[ATTR_CONFIG_ENTRY_ID]
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_not_found",
            translation_placeholders={"entry_id": entry_id},
        )
    if entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_not_loaded",
            translation_placeholders={"title": entry.title},
        )
    runtime = hass.data[DOMAIN][entry_id]
    if is_charger(runtime["model"]):
        # Chargers are only written through their own, opt-in entities.
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_is_charger",
            translation_placeholders={"title": entry.title},
        )
    if runtime.get("read_only"):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_is_read_only",
            translation_placeholders={"title": entry.title},
        )
    return runtime["coordinator"]


def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""

    async def write_register(call: ServiceCall) -> None:
        ok = await _coordinator(hass, call).write_single_register(
            call.data[ATTR_ADDRESS], call.data[ATTR_VALUE]
        )
        _LOGGER.info("write_register -> %s", ok)

    async def write_registers(call: ServiceCall) -> None:
        ok = await _coordinator(hass, call).write_multiple_registers(
            call.data[ATTR_ADDRESS], call.data[ATTR_VALUES]
        )
        _LOGGER.info("write_registers -> %s", ok)

    async def write_u32(call: ServiceCall) -> None:
        ok = await _coordinator(hass, call).write_u32(
            call.data[ATTR_ADDRESS], call.data[ATTR_VALUE], call.data[ATTR_WORD_ORDER]
        )
        _LOGGER.info("write_u32 -> %s", ok)

    for name, handler, schema in (
        ("write_register", write_register, WRITE_REGISTER_SCHEMA),
        ("write_registers", write_registers, WRITE_REGISTERS_SCHEMA),
        ("write_u32", write_u32, WRITE_U32_SCHEMA),
    ):
        async_register_admin_service(hass, DOMAIN, name, handler, schema=schema)
