"""Number entity read-back behavior."""
from __future__ import annotations

from types import SimpleNamespace

import pytest


def test_watt_policy_readback_preserves_fractional_register_step(number_module, models):
    entity = number_module.DeyeModbusNumber.__new__(number_module.DeyeModbusNumber)
    entity._coordinator = SimpleNamespace(data={"power": 1})
    entity._read_uid = "power"
    entity._read_factor = 12500 / 1000
    entity._watt_step_policy = models.WATT_STEP_POLICY_ROUND_DOWN
    entity._signed = False
    entity._attr_native_step = 1
    entity._attr_native_min_value = -15000
    entity._attr_native_max_value = 15000

    entity._sync_from_sensor()

    assert entity.native_value == 12.5


@pytest.mark.parametrize("configured_power", [12500, 3650])
def test_generic_model_readback_uses_configured_rated_power(
    number_module, models, controls, configured_power
):
    rated_power = models.rated_power("sun_sg05lp3_3ph", configured_power)
    control = next(
        control
        for control in models.apply_remote_power_unit(
            controls, "watt", rated_power, models.DEFAULT_WATT_STEP_POLICY
        )
        if control["unique_id"] == "remote_battery_constant_power"
    )
    entity = number_module.DeyeModbusNumber.__new__(number_module.DeyeModbusNumber)
    entity._coordinator = SimpleNamespace(data={control["read_unique_id"]: 1})
    entity._read_uid = control["read_unique_id"]
    entity._read_factor = control["read_factor"]
    entity._watt_step_policy = control["watt_step_policy"]
    entity._signed = control["signed"]
    entity._attr_native_step = control["step"]
    entity._attr_native_min_value = control["min"]
    entity._attr_native_max_value = control["max"]

    entity._sync_from_sensor()

    assert entity.native_value == rated_power / 1000
