"""Number platform - writable holding registers exposed as sliders/boxes."""
from __future__ import annotations
from typing import Any, Optional
import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import HomeAssistantError
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .charger import ChargerControl, ChargerControlError
from .const import DOMAIN
from .coordinator import DeyeModbusCoordinator
from .device_helper import build_device_info
from .models import watt_value_to_register

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coord: DeyeModbusCoordinator = data["coordinator"]
    entities = []
    for c in data.get("controls", []):
        if c.get("type") == "number":
            entities.append(DeyeModbusNumber(coord, entry, c))
        elif c.get("type") == "number32":
            entities.append(DeyeModbusNumber32(coord, entry, c))
    if data.get("charger_control"):
        entities.append(DeyeChargerCurrent(coord, entry, data["charger_control"]))
    _LOGGER.info("Adding %s Deye number entities", len(entities))
    if entities:
        async_add_entities(entities)


class DeyeModbusNumber(CoordinatorEntity[dict[str, Any]], NumberEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: DeyeModbusCoordinator, entry: ConfigEntry, cfg: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._entry = entry
        self._cfg = cfg
        self._address = int(cfg["address"])
        self._attr_name = cfg.get("name")
        uid = cfg.get("unique_id") or f"number_{self._address}"
        self._attr_unique_id = f"{entry.entry_id}_{uid}"
        self._attr_device_info = build_device_info(entry)
        self._attr_native_min_value = float(cfg.get("min", 0))
        self._attr_native_max_value = float(cfg.get("max", 100))
        self._attr_native_step = float(cfg.get("step", 1))
        self._attr_mode = NumberMode.SLIDER if cfg.get("mode", "slider") == "slider" else NumberMode.BOX
        self._attr_native_unit_of_measurement = cfg.get("unit_of_measurement")
        self._attr_entity_registry_enabled_default = bool(cfg.get("enabled_default", True))
        if cfg.get("icon"):
            self._attr_icon = cfg["icon"]
        ec = cfg.get("entity_category")
        if ec:
            try:
                self._attr_entity_category = EntityCategory(ec)
            except ValueError:
                _LOGGER.warning("Unknown entity_category %r for %s", ec, self._attr_name)
        self._write_factor = float(cfg.get("write_factor", 1.0))
        self._watt_step_policy = cfg.get("watt_step_policy")
        self._signed = bool(cfg.get("signed", False))
        self._read_uid: Optional[str] = cfg.get("read_unique_id")
        # The read-back sensor holds the raw register, so by default undo the
        # write factor (raw 4500 with write_factor 100 -> 45.0).
        self._read_factor = float(cfg.get("read_factor") or (1.0 / self._write_factor if self._write_factor else 1.0))
        self._value: float = max(self._attr_native_min_value, min(self._attr_native_max_value, 0.0))
        self._sync_from_sensor()

    @property
    def native_value(self) -> float:
        return self._value

    async def async_set_native_value(self, value: float) -> None:
        step = self._attr_native_step or 1.0
        minv, maxv = self._attr_native_min_value, self._attr_native_max_value
        if self._watt_step_policy:
            v = round(max(minv, min(maxv, value)), 6)
            try:
                raw = watt_value_to_register(v, self._read_factor, self._watt_step_policy)
            except ValueError as err:
                raise HomeAssistantError(
                    f"{v} W is not aligned to the inverter's register step ({self._read_factor} W)"
                ) from err
            v = round(raw * self._read_factor, 6)
        else:
            v = round(max(minv, min(maxv, round(value / step) * step)), 6)
            raw = int(round(v * self._write_factor))
        if self._signed and raw < 0:
            raw &= 0xFFFF
        ok = await self._coordinator.write_single_register(self._address, raw)
        if not ok:
            raise HomeAssistantError(
                f"Writing {self._attr_name} to the inverter failed (register {self._address}); see log"
            )
        self._value = v
        self.async_write_ha_state()

    def _sync_from_sensor(self) -> None:
        if not self._read_uid:
            return
        raw = (self._coordinator.data or {}).get(self._read_uid)
        if raw is None:
            return
        try:
            val = float(raw)
            if self._signed and val >= 0x8000:
                val -= 0x10000
            val *= self._read_factor
            step = self._attr_native_step or 1.0
            minv, maxv = self._attr_native_min_value, self._attr_native_max_value
            if not self._watt_step_policy:
                val = round(val / step) * step
            self._value = round(max(minv, min(maxv, val)), 6)
        except Exception:  # noqa: BLE001
            pass

    def _handle_coordinator_update(self) -> None:
        self._sync_from_sensor()
        self.async_write_ha_state()


class DeyeModbusNumber32(CoordinatorEntity[dict[str, Any]], NumberEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: DeyeModbusCoordinator, entry: ConfigEntry, cfg: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._entry = entry
        self._cfg = cfg
        self._base = int(cfg["base_address"])
        self._order = cfg.get("word_order", "high_low")
        self._attr_name = cfg.get("name")
        uid = cfg.get("unique_id") or f"number32_{self._base}"
        self._attr_unique_id = f"{entry.entry_id}_{uid}"
        self._attr_device_info = build_device_info(entry)
        self._attr_native_min_value = float(cfg.get("min", 0))
        self._attr_native_max_value = float(cfg.get("max", 4294967295))
        self._attr_native_step = float(cfg.get("step", 1))
        self._attr_mode = NumberMode.BOX if cfg.get("mode", "box") == "box" else NumberMode.SLIDER
        self._value: float = 0.0

    @property
    def native_value(self) -> float:
        return self._value

    async def async_set_native_value(self, value: float) -> None:
        v = int(max(self._attr_native_min_value, min(self._attr_native_max_value, round(value))))
        ok = await self._coordinator.write_u32(self._base, v, self._order)
        if ok:
            self._value = float(v)
            self.async_write_ha_state()
            await self._coordinator.async_request_refresh()


class DeyeChargerCurrent(CoordinatorEntity[dict[str, Any]], NumberEntity):
    """Experimental: charging current, written as the charger's power limit."""
    _attr_has_entity_name = True
    _attr_name = "Charging Current Limit (Experimental)"
    _attr_icon = "mdi:current-ac"
    _attr_native_unit_of_measurement = "A"
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: DeyeModbusCoordinator, entry: ConfigEntry, control: ChargerControl) -> None:
        super().__init__(coordinator)
        self._control = control
        self._attr_unique_id = f"{entry.entry_id}_evse_current_limit"
        self._attr_device_info = build_device_info(entry)
        self._attr_native_min_value = control.min_current
        self._attr_native_max_value = control.max_current
        self._control.observe((coordinator.data or {}).get("evse_power_limit"))

    @property
    def native_value(self) -> float:
        return self._control.current

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self._control.set_current(value)
        except ChargerControlError as err:
            raise HomeAssistantError(str(err)) from err
        finally:
            await self.coordinator.async_request_refresh()
        self.async_write_ha_state()

    def _handle_coordinator_update(self) -> None:
        self._control.observe((self.coordinator.data or {}).get("evse_power_limit"))
        self.async_write_ha_state()
