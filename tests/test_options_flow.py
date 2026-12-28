"""Options flow: the rated power follows the inverter model."""
from __future__ import annotations

import asyncio
import sys
import types
from types import SimpleNamespace

import pytest

from conftest import _install_stubs, _load, _stub

KNOWN_POWER = 12000
WATT, PERCENT = "watt", "percent"


class _Flow:
    def __init_subclass__(cls, **kwargs):
        pass

    def add_suggested_values_to_schema(self, schema, values):
        return schema

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}


def _any(*args, **kwargs):
    return lambda value: value


@pytest.fixture(scope="module")
def flow_module():
    _install_stubs()
    entries = types.ModuleType("homeassistant.config_entries")
    entries.ConfigFlow = entries.OptionsFlow = _Flow
    entries.ConfigEntry = object
    sys.modules.setdefault("homeassistant.config_entries", entries)
    sys.modules["homeassistant"].config_entries = sys.modules["homeassistant.config_entries"]
    if not hasattr(sys.modules["homeassistant.core"], "callback"):
        sys.modules["homeassistant.core"].callback = lambda func: func
    _stub("homeassistant.const", CONF_HOST="host", CONF_PORT="port")
    _stub(
        "homeassistant.helpers.selector",
        SelectSelector=_any,
        SelectSelectorConfig=dict,
        SelectSelectorMode=SimpleNamespace(DROPDOWN="dropdown"),
        SelectOptionDict=dict,
    )
    return _load("config_flow")


@pytest.fixture
def models(flow_module):
    """One known three-phase, one generic three-phase and one single-phase model."""
    module = _load("models")
    keys = [k for k in module.MODELS if not module.is_charger(k)]
    known = next(k for k in keys if module.get_model(k).get("rated_power") == KNOWN_POWER)
    other = next(k for k in keys if module.get_model(k).get("rated_power") == 8000)
    generic = next(
        k for k in keys if module.has_remote_power(k) and module.get_model(k).get("rated_power") is None
    )
    single = next(k for k in keys if not module.has_remote_power(k))
    return SimpleNamespace(known=known, other=other, generic=generic, single=single)


@pytest.fixture
def start(flow_module):
    def _start(**options):
        flow = flow_module.DeyeModbusOptionsFlow(None)
        flow.config_entry = SimpleNamespace(options=options, data={})
        return lambda **user_input: asyncio.run(flow.async_step_init(user_input or None))

    return _start


def _suggested(result):
    key = next(k for k in result["data_schema"].schema if k == "rated_power")
    return key.description["suggested_value"]


def test_known_model_fills_in_its_own_power(start, models):
    submit = start(model=models.known, remote_power_unit=WATT, rated_power=KNOWN_POWER)
    result = submit(model=models.other, remote_power_unit=WATT, rated_power=KNOWN_POWER)
    assert result["type"] == "create_entry"
    assert result["data"]["rated_power"] == 8000


def test_generic_model_asks_and_keeps_the_answer(start, models):
    submit = start(model=models.known, remote_power_unit=WATT, rated_power=KNOWN_POWER)
    result = submit(model=models.generic, remote_power_unit=WATT, rated_power=KNOWN_POWER)
    assert result["errors"] == {"base": "rated_power_required"}
    assert _suggested(result) is None
    result = submit(model=models.generic, remote_power_unit=WATT, rated_power=8000)
    assert result["type"] == "create_entry"
    assert result["data"]["rated_power"] == 8000


@pytest.mark.parametrize("unit", [PERCENT, WATT])
def test_power_entered_together_with_the_model_is_kept(start, models, unit):
    submit = start(model=models.known, remote_power_unit=unit, rated_power=KNOWN_POWER)
    result = submit(model=models.generic, remote_power_unit=unit, rated_power=8000)
    assert result["type"] == "create_entry"
    assert result["data"]["rated_power"] == 8000


def test_old_models_power_is_not_kept_in_percent(start, models):
    submit = start(model=models.known, remote_power_unit=PERCENT, rated_power=KNOWN_POWER)
    result = submit(model=models.generic, remote_power_unit=PERCENT, rated_power=KNOWN_POWER)
    assert result["type"] == "create_entry"
    assert result["data"].get("rated_power") is None


def test_unchanged_generic_model_keeps_its_power(start, models):
    submit = start(model=models.generic, remote_power_unit=WATT, rated_power=9000)
    assert _suggested(submit()) == 9000
    result = submit(model=models.generic, remote_power_unit=WATT, rated_power=9000)
    assert result["data"]["rated_power"] == 9000


def test_switching_to_single_phase_saves_at_once(start, models):
    submit = start(model=models.known, remote_power_unit=WATT, rated_power=KNOWN_POWER)
    result = submit(model=models.single, remote_power_unit=WATT, rated_power=KNOWN_POWER)
    assert result["type"] == "create_entry"
    assert "rated_power" not in result["data"]
