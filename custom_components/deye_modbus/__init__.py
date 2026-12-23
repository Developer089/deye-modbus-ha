"""The Deye Modbus integration."""
from __future__ import annotations
import logging

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform, CONF_HOST, CONF_PORT
from homeassistant.helpers import entity_registry as er
import homeassistant.helpers.config_validation as cv

from .const import (
    DOMAIN, CONF_UNIT_ID, CONF_SCAN_INTERVAL, CONF_MODEL, DEFAULT_SCAN_SECONDS,
    DEFAULT_PORT, DEFAULT_UNIT_ID,
    CONF_TRANSPORT, DEFAULT_TRANSPORT, CONF_BAUDRATE, DEFAULT_BAUDRATE,
    CONF_BYTESIZE, DEFAULT_BYTESIZE, CONF_PARITY, DEFAULT_PARITY,
    CONF_STOPBITS, DEFAULT_STOPBITS, CONF_ADDR_OFFSET, DEFAULT_ADDR_OFFSET,
    MIN_SCAN_SECONDS, MAX_SCAN_SECONDS, CONF_WRITE_MODE, DEFAULT_WRITE_MODE,
    CONF_LOGGER_SERIAL, TRANSPORT_SOLARMAN_V5,
    CONF_EXPERIMENTAL_CONTROL, CONF_CHARGER_PHASES,
    CONF_RATED_POWER, DEFAULT_RATED_POWER, CONF_REMOTE_POWER_UNIT,
)
from .charger import ChargerControl
from .coordinator import DeyeModbusCoordinator, RegisterDef
from .mapping import load_register_mapping
from .models import (
    apply_model_limits, apply_remote_power_unit, charger_phases,
    default_remote_power_unit, get_model, is_charger,
)
from .optional import drop_unused_readbacks
from .tou import derive_tou_end_controls

_LOGGER = logging.getLogger(__name__)
PLATFORMS: list[Platform] = [
    Platform.SENSOR, Platform.SWITCH, Platform.SELECT, Platform.NUMBER, Platform.TIME,
]

# Entity platform that serves each control ``type`` from the register map.
_CONTROL_PLATFORM = {
    "switch": "switch", "select": "select", "select32": "select",
    "number": "number", "number32": "number", "time": "time",
}

# Entities of the experimental charger control: (platform, unique_id suffix).
CHARGER_CONTROL_ENTITIES = (("switch", "evse_charging_allowed"), ("number", "evse_current_limit"))

# This integration is set up only via the UI config flow (no YAML config).
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Fields accepted by RegisterDef - anything else in the YAML is ignored.
_REGISTER_FIELDS = {
    "name", "unique_id", "register_type", "address", "count", "scale", "offset",
    "unit_of_measurement", "device_class", "state_class", "signed", "word_order",
    "options", "mask", "icon", "enabled_default", "precision", "entity_category",
    "high_address", "optional", "sum_addresses",
}


def _ensure_uid(base: str | None, prefix: str, address: int) -> str:
    base = (base or "").strip()
    return base if base else f"{prefix}_{address}"


def _auto_inject_readbacks(sensors: list[dict], controls: list[dict]) -> tuple[list[dict], list[dict]]:
    """Give every writable control a hidden holding sensor to read its state back."""
    for s in sensors:
        s["unique_id"] = _ensure_uid(s.get("unique_id"), "s", int(s.get("address", 0)))
    sensor_uids = {s["unique_id"] for s in sensors}
    for c in controls:
        addr = c.get("address", c.get("base_address", 0))
        c["unique_id"] = _ensure_uid(c.get("unique_id"), c.get("type", "c"), int(addr))
        if c.get("type") in ("select32", "number32"):
            rb_uid = c.get("read_unique_id") or f"rb_{c['unique_id']}"
            if rb_uid not in sensor_uids:
                sensors.append({
                    "name": f"RB {c.get('name', c['unique_id'])}",
                    "unique_id": rb_uid, "register_type": "holding",
                    "address": int(c["base_address"]), "count": 2, "scale": 1.0,
                    "enabled_default": False,
                })
                sensor_uids.add(rb_uid)
            c["read_unique_id"] = rb_uid
            continue
        if not addr:
            continue
        if not c.get("read_unique_id"):
            rb_uid = f"rb_{c['unique_id']}"
            if rb_uid not in sensor_uids:
                sensors.append({
                    "name": f"RB {c.get('name', c['unique_id'])}",
                    "unique_id": rb_uid, "register_type": "holding",
                    "address": int(addr), "count": 1, "scale": 1.0,
                    "enabled_default": False,
                    "optional": bool(c.get("optional", False)),
                })
                sensor_uids.add(rb_uid)
            c["read_unique_id"] = rb_uid
    return sensors, controls


def _control_is_enabled(hass: HomeAssistant, entry: ConfigEntry, control: dict) -> bool:
    """Whether the control's entity exists and is not disabled."""
    platform = _CONTROL_PLATFORM.get(control.get("type"))
    if not platform:
        return False
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{control['unique_id']}")
    reg_entry = registry.async_get(entity_id) if entity_id else None
    return reg_entry is not None and reg_entry.disabled_by is None


def _remove_charger_controls(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Forget the charger controls, so they come back disabled when re-enabled."""
    registry = er.async_get(hass)
    for platform, key in CHARGER_CONTROL_ENTITIES:
        entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
        if entity_id:
            registry.async_remove(entity_id)


def _migrate_entity_registry(hass: HomeAssistant, entry: ConfigEntry, controls: list[dict]) -> None:
    """Carry already-registered control entities over a register-map change.

    * A control that moved to another platform (the TOU times were ``number``
      and are now ``time``) leaves a dead entity behind - remove it.
    * A control whose map default changed from disabled to enabled stays
      disabled in existing installs, because Home Assistant only applies the
      default on first registration. Re-enable it, but only if the integration
      (not the user) disabled it.
    """
    registry = er.async_get(hass)
    for c in controls:
        platform = _CONTROL_PLATFORM.get(c.get("type"))
        if not platform:
            continue
        unique_id = f"{entry.entry_id}_{c['unique_id']}"
        for other in set(_CONTROL_PLATFORM.values()) - {platform}:
            stale = registry.async_get_entity_id(other, DOMAIN, unique_id)
            if stale:
                _LOGGER.info("Removing %s: %s is now a %s entity", stale, c.get("name"), platform)
                registry.async_remove(stale)
        if not c.get("enabled_default", True):
            continue
        entity_id = registry.async_get_entity_id(platform, DOMAIN, unique_id)
        reg_entry = registry.async_get(entity_id) if entity_id else None
        if reg_entry and reg_entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
            registry.async_update_entity(entity_id, disabled_by=None)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    host = entry.data[CONF_HOST]
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)
    unit_id = entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)
    # The model can be changed later in the options; entity IDs do not depend on it.
    model_key = entry.options.get(CONF_MODEL, entry.data.get(CONF_MODEL))
    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_SECONDS))
    scan_interval = max(MIN_SCAN_SECONDS, min(MAX_SCAN_SECONDS, int(scan_interval)))
    transport = entry.options.get(CONF_TRANSPORT, entry.data.get(CONF_TRANSPORT, DEFAULT_TRANSPORT))
    addr_offset = entry.options.get(CONF_ADDR_OFFSET, DEFAULT_ADDR_OFFSET)
    write_mode = entry.options.get(CONF_WRITE_MODE, DEFAULT_WRITE_MODE)
    charger = is_charger(model_key)
    charger_control = charger and entry.options.get(CONF_EXPERIMENTAL_CONTROL) is True
    if charger:
        transport, addr_offset = TRANSPORT_SOLARMAN_V5, 0
    serial_params = {
        "baudrate": entry.options.get(CONF_BAUDRATE, DEFAULT_BAUDRATE),
        "bytesize": entry.options.get(CONF_BYTESIZE, DEFAULT_BYTESIZE),
        "parity": entry.options.get(CONF_PARITY, DEFAULT_PARITY),
        "stopbits": entry.options.get(CONF_STOPBITS, DEFAULT_STOPBITS),
    }

    mapping = await hass.async_add_executor_job(load_register_mapping, model_key)
    sensors_cfg = list(mapping.get("sensors", []))
    controls_cfg = list(mapping.get("controls", []))
    sensors_cfg, controls_cfg = _auto_inject_readbacks(sensors_cfg, controls_cfg)
    sensors_cfg = drop_unused_readbacks(
        sensors_cfg, controls_cfg, lambda c: _control_is_enabled(hass, entry, c)
    )
    controls_cfg = apply_model_limits(controls_cfg, model_key)
    rated_power = entry.options.get(
        CONF_RATED_POWER,
        entry.data.get(
            CONF_RATED_POWER,
            get_model(model_key).get("rated_power", DEFAULT_RATED_POWER),
        ),
    )
    power_unit = entry.options.get(
        CONF_REMOTE_POWER_UNIT,
        entry.data.get(CONF_REMOTE_POWER_UNIT, default_remote_power_unit(model_key)),
    )
    controls_cfg = apply_remote_power_unit(controls_cfg, power_unit, rated_power)
    controls_cfg += derive_tou_end_controls(controls_cfg)
    _LOGGER.info("Deye map path: %s (%s sensors, %s controls)",
                 mapping.get("path"), len(sensors_cfg), len(controls_cfg))

    registers = [
        RegisterDef(**{k: v for k, v in r.items() if k in _REGISTER_FIELDS})
        for r in sensors_cfg
    ]
    coordinator = DeyeModbusCoordinator(
        hass, host, port, unit_id, registers, scan_interval,
        transport=transport, serial_params=serial_params, address_offset=addr_offset,
        write_mode=write_mode, logger_serial=entry.data.get(CONF_LOGGER_SERIAL),
        allow_control=charger_control,
    )
    control = None
    if charger_control:
        control = ChargerControl(
            coordinator, max_current=get_model(model_key)["max_current"],
            phases=charger_phases(model_key, entry.options.get(CONF_CHARGER_PHASES)),
        )
    elif charger:
        _remove_charger_controls(hass, entry)
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator, "registers": registers,
        "controls": controls_cfg, "model": model_key,
        "charger_control": control,
    }
    await coordinator.async_config_entry_first_refresh()
    _migrate_entity_registry(hass, entry, controls_cfg)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    if charger:
        # The write actions must keep addressing the inverter.
        return True

    async def _svc_write_register(call: ServiceCall):
        ok = await coordinator.write_single_register(int(call.data["address"]), int(call.data["value"]))
        _LOGGER.info("write_register -> %s", ok)

    async def _svc_write_registers(call: ServiceCall):
        addr = int(call.data["address"])
        values = [int(v) for v in call.data["values"]]
        ok = await coordinator.write_multiple_registers(addr, values)
        _LOGGER.info("write_registers -> %s", ok)

    async def _svc_write_u32(call: ServiceCall):
        addr = int(call.data["address"])
        value = int(call.data["value"])
        word_order = call.data.get("word_order", "high_low")
        ok = await coordinator.write_u32(addr, value, word_order)
        _LOGGER.info("write_u32 -> %s", ok)

    hass.services.async_register(DOMAIN, "write_register", _svc_write_register)
    hass.services.async_register(DOMAIN, "write_registers", _svc_write_registers)
    hass.services.async_register(DOMAIN, "write_u32", _svc_write_u32)
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator: DeyeModbusCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    await coordinator.async_close()
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
