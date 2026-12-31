"""Inverters behind a Solarman V5 logger: setup, options, polling, no writes."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from conftest import _load
from test_evse import SERIAL, FakeLogger, with_logger
from test_options_flow import flow_module, models, start  # noqa: F401 - fixtures

V5 = "solarman_v5"


def _flow(flow_module, port, **user_input):  # noqa: F811
    flow = flow_module.DeyeModbusConfigFlow()

    async def unique_id(value):
        flow.unique_id = value

    flow.async_set_unique_id = unique_id
    flow._abort_if_unique_id_configured = lambda: None
    return flow, {"host": "127.0.0.1", "port": port, "unit_id": 1, "transport": V5, **user_input}


def test_setup_asks_for_the_serial_and_checks_it(flow_module, models, solarman_v5):  # noqa: F811
    logger = FakeLogger(solarman_v5, unit=1)

    async def action(port):
        flow, user_input = _flow(flow_module, port, model=models.known)
        form = await flow.async_step_user(user_input)
        assert (form["step_id"], form["errors"]) == ("logger", {})
        return await flow.async_step_logger({"logger_serial": SERIAL})

    result = with_logger(logger, action)
    assert result["type"] == "create_entry"
    assert (result["data"]["transport"], result["data"]["logger_serial"]) == (V5, SERIAL)
    assert logger.requests == [(1, 3, 0, 1)]


def test_setup_reports_an_inverter_that_does_not_answer(flow_module, models, solarman_v5):  # noqa: F811
    async def action(port):
        flow, user_input = _flow(flow_module, port, model=models.known)
        await flow.async_step_user(user_input)
        server_gone = {**flow._user_input, "port": 1}
        flow._user_input = server_gone
        return await flow.async_step_logger({"logger_serial": SERIAL})

    result = with_logger(FakeLogger(solarman_v5), action)
    assert (result["type"], result["errors"]) == ("form", {"base": "inverter_no_answer"})


def test_other_transports_need_no_serial(flow_module, models):  # noqa: F811
    flow, user_input = _flow(flow_module, 502, model=models.known, transport="tcp")
    result = asyncio.run(flow.async_step_user(user_input))
    assert result["type"] == "create_entry"


def test_options_switch_an_existing_inverter_to_v5(start, models):  # noqa: F811
    submit = start(model=models.known)
    result = submit(model=models.known, transport=V5)
    assert result["errors"] == {"base": "logger_serial_required"}
    result = submit(model=models.known, transport=V5, logger_serial=SERIAL)
    assert result["type"] == "create_entry"
    assert (result["data"]["transport"], result["data"]["logger_serial"]) == (V5, SERIAL)


@pytest.mark.parametrize("map_fixture", ["register_map", "single_phase_map"])
def test_poll_reads_the_whole_map(request, coordinator_module, solarman_v5, map_fixture):
    fields = coordinator_module.RegisterDef.__dataclass_fields__
    sensors = request.getfixturevalue(map_fixture)["sensors"]
    registers = [coordinator_module.RegisterDef(**{k: v for k, v in s.items() if k in fields}) for s in sensors]
    # The logger's own heartbeat, the frame that broke the Modbus TCP client.
    heartbeat = FakeLogger(solarman_v5).reply(1, b"", control=0x4710)
    logger = FakeLogger(solarman_v5, unit=1, noise=heartbeat)

    async def action(port):
        coord = coordinator_module.DeyeModbusCoordinator(
            hass=None, host="127.0.0.1", port=port, unit_id=1, registers=registers,
            scan_interval=15, transport=V5, logger_serial=SERIAL,
        )
        data = await coord._async_update_data()
        written = await coord.write_single_register(145, 1)
        await coord.async_close()
        return data, written

    data, written = with_logger(logger, action)
    assert set(data) == {r.unique_id for r in registers}
    assert None not in data.values()
    assert not written
    assert {function for _, function, _, _ in logger.requests} == {3}
    assert max(count for *_, count in logger.requests) <= 125
