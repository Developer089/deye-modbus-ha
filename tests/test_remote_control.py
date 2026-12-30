"""Remote control block of the three-phase map (registers 1100-1111)."""
from __future__ import annotations

import asyncio

import pytest

REMOTE = {
    "remote_mode": 1100,
    "remote_mode_watchdog_time": 1101,
    "remote_inverter_output_power_control_mode": 1104,
    "remote_battery_control_mode": 1105,
    "remote_ac_power_control_mode": 1106,
    "remote_battery_constant_power": 1109,
    "remote_battery_soc": 1110,
    "remote_setting_inv_output_power_3phase": 1111,
}


@pytest.fixture
def remote(controls):
    return {c["unique_id"]: c for c in controls if c["address"] >= 1100}


def test_addresses(remote):
    assert {uid: c["address"] for uid, c in remote.items()} == REMOTE


def test_disabled_and_optional(remote):
    for uid, control in remote.items():
        assert control["enabled_default"] is False, uid
        assert control["optional"] is True, uid


def test_watchdog_cannot_be_switched_off(remote):
    watchdog = remote["remote_mode_watchdog_time"]
    assert (watchdog["min"], watchdog["max"]) == (10, 18000)


def test_map_setpoints_use_tenths_of_a_percent(remote):
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        assert remote[uid]["unit_of_measurement"] == "%"
        assert remote[uid]["step"] == 0.1
        assert remote[uid]["write_factor"] == 10
    assert remote["remote_battery_soc"]["write_factor"] == 10
    assert not remote["remote_battery_soc"].get("signed")
    assert remote["remote_battery_constant_power"]["signed"] is True


def test_watt_mode_uses_watt_unit(models, controls):
    watt_controls = models.apply_remote_power_unit(controls, "watt", 12000)
    by_uid = {control["unique_id"]: control for control in watt_controls}
    assert models.DEFAULT_WATT_STEP_POLICY == models.WATT_STEP_POLICY_ROUND
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        assert by_uid[uid]["unit_of_measurement"] == "W"
        assert by_uid[uid]["step"] == 1
        assert by_uid[uid]["watt_step_policy"] == models.WATT_STEP_POLICY_ROUND
        assert by_uid[uid]["write_factor"] == 1000 / 12000


def test_watt_round_down_uses_register_resolution(models, controls):
    watt_controls = models.apply_remote_power_unit(
        controls, "watt", 12000, models.WATT_STEP_POLICY_ROUND_DOWN
    )
    by_uid = {control["unique_id"]: control for control in watt_controls}
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        control = by_uid[uid]
        assert control["step"] == 1
        assert models.watt_value_to_register(-15, control["read_factor"], control["watt_step_policy"]) == -1
        assert models.watt_value_to_register(19, control["read_factor"], control["watt_step_policy"]) == 1
        assert models.watt_value_to_register(-15, control["read_factor"], control["watt_step_policy"]) * control["read_factor"] == -12
        assert models.watt_value_to_register(19, control["read_factor"], control["watt_step_policy"]) * control["read_factor"] == 12


def test_watt_rounds_to_nearest_register_step(models):
    assert models.watt_value_to_register(5, 12, models.WATT_STEP_POLICY_ROUND) == 0
    assert models.watt_value_to_register(6, 12, models.WATT_STEP_POLICY_ROUND) == 1
    assert models.watt_value_to_register(12, 12, models.WATT_STEP_POLICY_ROUND) == 1
    assert models.watt_value_to_register(17, 12, models.WATT_STEP_POLICY_ROUND) == 1
    assert models.watt_value_to_register(19, 12, models.WATT_STEP_POLICY_ROUND) == 2
    assert models.watt_value_to_register(-5, 12, models.WATT_STEP_POLICY_ROUND) == 0
    assert models.watt_value_to_register(-6, 12, models.WATT_STEP_POLICY_ROUND) == -1
    assert models.watt_value_to_register(-12, 12, models.WATT_STEP_POLICY_ROUND) == -1
    assert models.watt_value_to_register(-19, 12, models.WATT_STEP_POLICY_ROUND) == -2
    assert models.watt_value_to_register(-12000, 12, models.WATT_STEP_POLICY_ROUND) == -12000/12
    assert models.watt_value_to_register(-12500, 12, models.WATT_STEP_POLICY_ROUND) == -12504/12


def test_watt_reject_policy_requires_exact_register_step(models):
    assert models.watt_value_to_register(24, 12, models.WATT_STEP_POLICY_REJECT) == 2
    with pytest.raises(ValueError, match="not aligned"):
        models.watt_value_to_register(19, 12, models.WATT_STEP_POLICY_REJECT)
        models.watt_value_to_register(-7, 12, models.WATT_STEP_POLICY_REJECT)


def test_watt_reject_policy_exposes_only_register_steps(models, controls):
    watt_controls = models.apply_remote_power_unit(
        controls, "watt", 12000, models.WATT_STEP_POLICY_REJECT
    )
    by_uid = {control["unique_id"]: control for control in watt_controls}
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        assert by_uid[uid]["step"] == 12
        assert by_uid[uid]["watt_step_policy"] == models.WATT_STEP_POLICY_REJECT


@pytest.mark.parametrize("rated_power", [5000, 12000, 15000])
def test_watt_steps_convert_to_exact_register_steps(models, controls, rated_power):
    watt_controls = models.apply_remote_power_unit(
        controls, "watt", rated_power, models.WATT_STEP_POLICY_REJECT
    )
    by_uid = {control["unique_id"]: control for control in watt_controls}
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        control = by_uid[uid]
        for register_step in range(-1200, 1201):
            watts = register_step * control["step"]
            assert models.watt_value_to_register(
                watts, control["read_factor"], control["watt_step_policy"]
            ) == register_step


def test_readbacks_follow_enabled_entities(optional, controls):
    sensors = [{"unique_id": c["read_unique_id"]} for c in controls]
    none_enabled = optional.drop_unused_readbacks(sensors, controls, lambda c: False)
    assert len(none_enabled) == len(sensors) - len(REMOTE)
    one_enabled = optional.drop_unused_readbacks(sensors, controls, lambda c: c["unique_id"] == "remote_mode")
    assert {"unique_id": "rb_remote_mode"} in one_enabled
    assert len(one_enabled) == len(none_enabled) + 1


def test_failed_optional_read_keeps_the_poll(coordinator_module):
    reg = coordinator_module.RegisterDef
    coord = coordinator_module.DeyeModbusCoordinator(
        hass=None, host="localhost", port=502, unit_id=1, scan_interval=15,
        registers=[
            reg(name="SOC", unique_id="soc", address=588),
            reg(name="RB", unique_id="rb", address=1100, optional=True),
        ],
    )

    async def read(address, count):
        if address >= 1100:
            raise TimeoutError
        return [55] * count

    coord._read_holding = read
    assert asyncio.run(coord._async_update_data()) == {"soc": 55}
