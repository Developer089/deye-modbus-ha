"""Write actions: validation, admin registration and picking the inverter."""
from __future__ import annotations

import asyncio
import enum
import sys
from types import SimpleNamespace

import pytest
import voluptuous as vol

from conftest import _install_stubs, _load, _stub


class _State(enum.Enum):
    LOADED = "loaded"
    NOT_LOADED = "not_loaded"


class _ServiceValidationError(Exception):
    def __init__(self, *args, translation_key=None, **kwargs):
        super().__init__(translation_key)
        self.translation_key = translation_key


def _register_admin(hass, domain, name, handler, schema=None):
    hass.admin_services[name] = (handler, schema)


@pytest.fixture(scope="module")
def services():
    _install_stubs()
    _stub("homeassistant.config_entries")
    sys.modules["homeassistant.config_entries"].ConfigEntryState = _State
    sys.modules["homeassistant.core"].ServiceCall = object
    _stub("homeassistant.exceptions")
    sys.modules["homeassistant.exceptions"].ServiceValidationError = _ServiceValidationError
    _stub("homeassistant.helpers.service", async_register_admin_service=_register_admin)
    return _load("services")


class _Coordinator:
    def __init__(self):
        self.writes = []

    async def write_single_register(self, *args):
        self.writes.append(args)
        return True

    write_multiple_registers = write_u32 = write_single_register


@pytest.fixture
def hass(services):
    models = _load("models")
    charger = next(k for k in models.MODELS if models.is_charger(k))
    entries, runtime = {}, {}
    for entry_id, model, state, domain in (
        ("first", models.DEFAULT_MODEL, _State.LOADED, "deye_modbus"),
        ("second", models.DEFAULT_MODEL, _State.LOADED, "deye_modbus"),
        ("unloaded", models.DEFAULT_MODEL, _State.NOT_LOADED, "deye_modbus"),
        ("charger", charger, _State.LOADED, "deye_modbus"),
        ("v5", models.DEFAULT_MODEL, _State.LOADED, "deye_modbus"),
        ("foreign", None, _State.LOADED, "other"),
    ):
        entries[entry_id] = SimpleNamespace(domain=domain, state=state, title=entry_id)
        if domain == "deye_modbus" and state is _State.LOADED:
            runtime[entry_id] = {"coordinator": _Coordinator(), "model": model, "read_only": entry_id == "v5"}
    hass = SimpleNamespace(
        admin_services={},
        data={"deye_modbus": runtime},
        config_entries=SimpleNamespace(async_get_entry=entries.get),
    )
    services.async_setup_services(hass)
    return hass


def _call(hass, name, **data):
    handler, schema = hass.admin_services[name]
    asyncio.run(handler(SimpleNamespace(data=schema(data))))


def _writes(hass, entry_id):
    return hass.data["deye_modbus"][entry_id]["coordinator"].writes


def test_all_actions_are_admin_only(hass):
    assert set(hass.admin_services) == {"write_register", "write_registers", "write_u32"}


def test_each_call_reaches_the_chosen_inverter(hass):
    _call(hass, "write_register", config_entry_id="first", address=145, value=1)
    _call(hass, "write_registers", config_entry_id="second", address=148, values=[0, 65535])
    _call(hass, "write_u32", config_entry_id="second", address=10, value=0xFFFFFFFF)
    assert _writes(hass, "first") == [(145, 1)]
    assert _writes(hass, "second") == [(148, [0, 65535]), (10, 0xFFFFFFFF, "high_low")]


@pytest.mark.parametrize(("entry_id", "key"), [
    ("missing", "entry_not_found"),
    ("foreign", "entry_not_found"),
    ("unloaded", "entry_not_loaded"),
    ("charger", "entry_is_charger"),
    ("v5", "entry_is_read_only"),
])
def test_other_entries_are_refused(hass, entry_id, key):
    with pytest.raises(_ServiceValidationError) as err:
        _call(hass, "write_register", config_entry_id=entry_id, address=1, value=1)
    assert err.value.translation_key == key


@pytest.mark.parametrize(("name", "data"), [
    ("write_register", {"address": 1}),
    ("write_register", {"value": 1}),
    ("write_register", {"address": 65536, "value": 1}),
    ("write_register", {"address": -1, "value": 1}),
    ("write_register", {"address": 1, "value": 65536}),
    ("write_register", {"address": 1, "value": -1}),
    ("write_register", {"address": 1, "value": "x"}),
    ("write_registers", {"address": 1, "values": 5}),
    ("write_registers", {"address": 1, "values": []}),
    ("write_registers", {"address": 1, "values": [1, 65536]}),
    ("write_registers", {"address": 1, "values": [0] * 124}),
    ("write_registers", {"address": 65535, "values": [1, 2]}),
    ("write_u32", {"address": 65535, "value": 1}),
    ("write_u32", {"address": 1, "value": 0x100000000}),
    ("write_u32", {"address": 1, "value": 1, "word_order": "middle"}),
])
def test_invalid_data_is_refused_before_writing(hass, name, data):
    with pytest.raises(vol.Invalid):
        _call(hass, name, config_entry_id="first", **data)
    assert _writes(hass, "first") == []


def test_config_entry_id_is_required(hass):
    with pytest.raises(vol.Invalid):
        _call(hass, "write_register", address=1, value=1)
