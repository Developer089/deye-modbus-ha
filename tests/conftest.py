"""Load the integration's pure-Python modules without Home Assistant.

``custom_components/deye_modbus/__init__.py`` imports Home Assistant, so the
modules under test are imported from a stand-in package instead. ``models.py``,
``charger.py``, ``optional.py``, ``solarman_v5.py`` and ``tou.py`` have no dependencies; ``coordinator.py`` only needs a couple of
Home Assistant and pymodbus names, which are stubbed here.
"""
from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path

import pytest
import yaml

PACKAGE_DIR = Path(__file__).resolve().parent.parent / "custom_components" / "deye_modbus"
MAPS = PACKAGE_DIR / "maps"
MAP_PATH = MAPS / "sun_3ph_hybrid.yaml"
SINGLE_PHASE_MAP_PATH = MAPS / "sun_1ph_hybrid.yaml"


def _stub(name: str, **attrs) -> None:
    if name in sys.modules:
        return
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    sys.modules[name] = module


class _DataUpdateCoordinator:
    def __init__(self, hass, logger, name=None, update_interval=None):
        self.hass = hass

    def __class_getitem__(cls, item):
        return cls

    async def async_request_refresh(self):
        return None


class _CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    def __class_getitem__(cls, item):
        return cls


class _UpdateFailed(Exception):
    pass


def _install_stubs() -> None:
    _stub("homeassistant")
    _stub("homeassistant.core", HomeAssistant=object)
    _stub("homeassistant.components")
    _stub(
        "homeassistant.components.number",
        NumberEntity=object,
        NumberMode=types.SimpleNamespace(SLIDER="slider", BOX="box"),
    )
    _stub("homeassistant.config_entries", ConfigEntry=object)
    _stub("homeassistant.exceptions", HomeAssistantError=Exception)
    _stub("homeassistant.const", CONF_HOST="host", CONF_PORT="port")
    _stub("homeassistant.helpers")
    _stub(
        "homeassistant.helpers.entity",
        EntityCategory=types.SimpleNamespace(CONFIG="config", DIAGNOSTIC="diagnostic"),
        DeviceInfo=dict,
    )
    _stub("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
    _stub(
        "homeassistant.helpers.update_coordinator",
        DataUpdateCoordinator=_DataUpdateCoordinator,
        CoordinatorEntity=_CoordinatorEntity,
        UpdateFailed=_UpdateFailed,
    )
    _stub("pymodbus")
    _stub("pymodbus.client", AsyncModbusTcpClient=object, AsyncModbusSerialClient=object)


def _load(name: str):
    # A bare package object lets the modules import each other relatively
    # without running the integration's __init__.py.
    if "deye_modbus" not in sys.modules:
        package = types.ModuleType("deye_modbus")
        package.__path__ = [str(PACKAGE_DIR)]
        sys.modules["deye_modbus"] = package
    return importlib.import_module(f"deye_modbus.{name}")


def _with_readbacks(register_map: dict) -> list[dict]:
    """The map's controls with read-back ids as ``_auto_inject_readbacks`` sets them."""
    result = []
    for control in register_map["controls"]:
        control = dict(control)
        if not control.get("read_unique_id"):
            control["read_unique_id"] = f"rb_{control['unique_id']}"
        result.append(control)
    return result


@pytest.fixture(scope="session")
def models():
    return _load("models")


@pytest.fixture(scope="session")
def tou():
    return _load("tou")


@pytest.fixture(scope="session")
def optional():
    return _load("optional")


@pytest.fixture(scope="session")
def solarman_v5():
    return _load("solarman_v5")


@pytest.fixture(scope="session")
def charger():
    return _load("charger")


@pytest.fixture(scope="session")
def number_module():
    _install_stubs()
    return _load("number")


@pytest.fixture(scope="session")
def coordinator_module():
    _install_stubs()
    return _load("coordinator")


@pytest.fixture(scope="session")
def register_map() -> dict:
    with MAP_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@pytest.fixture(scope="session")
def single_phase_map() -> dict:
    with SINGLE_PHASE_MAP_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@pytest.fixture
def controls(register_map) -> list[dict]:
    return _with_readbacks(register_map)


@pytest.fixture
def single_phase_controls(single_phase_map) -> list[dict]:
    return _with_readbacks(single_phase_map)
