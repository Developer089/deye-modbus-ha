"""Model list and per-model control limits."""
from __future__ import annotations

import pytest

# Datasheet max battery charge/discharge current per SUN-*K-SG05LP3-EU-SM2.
DATASHEET_CURRENT = {
    "sun5k_sg05lp3": 120,
    "sun6k_sg05lp3": 135,
    "sun8k_sg05lp3": 190,
    "sun10k_sg05lp3": 210,
    "sun12k_sg05lp3": 240,
    "sun15k_sg05lp3": 280,
}
CURRENT_CONTROLS = (
    "batt_max_charge_current",
    "batt_max_discharge_current",
    "grid_charge_current",
    "gen_charge_current",
)


def _by_uid(controls):
    return {c["unique_id"]: c for c in controls}


def test_existing_model_keys_are_kept(models):
    # Config entries store these keys; removing one would break existing installs.
    for key in ("sun12k_sg05lp3", "sun_sg05lp3_3ph", "sun_sg04lp3_3ph"):
        assert key in models.MODELS
    assert models.DEFAULT_MODEL == "sun12k_sg05lp3"
    assert models.get_model("sun12k_sg05lp3")["model"] == "SUN-12K-SG05LP3"


def test_15k_is_offered(models):
    model = models.get_model("sun15k_sg05lp3")
    assert model["model"] == "SUN-15K-SG05LP3"
    assert model["map"] == "sun_3ph_hybrid.yaml"
    assert "sun15k_sg05lp3" in models.model_options()


def test_unknown_model_falls_back_to_default(models):
    assert models.get_model("nope") is models.MODELS[models.DEFAULT_MODEL]
    assert models.get_model(None) is models.MODELS[models.DEFAULT_MODEL]


def test_every_model_map_exists(models, register_map):
    import pathlib

    maps_dir = pathlib.Path(__file__).resolve().parent.parent / "custom_components" / "deye_modbus" / "maps"
    for key, model in models.MODELS.items():
        assert (maps_dir / model["map"]).is_file(), key


def test_limits_only_name_existing_number_controls(models, controls):
    numbers = {c["unique_id"] for c in controls if c["type"] in ("number", "number32")}
    for key, model in models.MODELS.items():
        unknown = set(model.get("limits", {})) - numbers
        assert not unknown, f"{key}: {sorted(unknown)}"


@pytest.mark.parametrize("key,current", sorted(DATASHEET_CURRENT.items()))
def test_battery_currents_follow_datasheet(models, controls, key, current):
    limited = _by_uid(models.apply_model_limits(controls, key))
    for uid in CURRENT_CONTROLS:
        assert limited[uid]["max"] == current


def test_12k_limits_match_the_shared_map(models, controls):
    # The 12K was the reference model: its limits must not change.
    assert _by_uid(models.apply_model_limits(controls, "sun12k_sg05lp3")) == _by_uid(controls)


@pytest.mark.parametrize("key", ["sun_sg05lp3_3ph", "sun_sg04lp3_3ph"])
def test_generic_models_keep_map_limits(models, controls, key):
    assert models.apply_model_limits(controls, key) == controls


def test_15k_power_ceilings_are_raised(models, controls):
    limited = _by_uid(models.apply_model_limits(controls, "sun15k_sg05lp3"))
    assert limited["max_sell_power"]["max"] == 24000  # register 340, PV side
    for uid in ["max_grid_output_power", *(f"tou_power_{n}" for n in range(1, 7))]:
        assert limited[uid]["max"] >= 15000


def test_apply_model_limits_does_not_mutate_input(models, controls):
    before = [dict(c) for c in controls]
    models.apply_model_limits(controls, "sun5k_sg05lp3")
    assert controls == before


def test_remote_power_controls_use_configured_rated_power(models, controls):
    limited = _by_uid(models.apply_rated_power(controls, 15000))
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        assert limited[uid]["min"] == -18000
        assert limited[uid]["max"] == 18000
        assert limited[uid]["step"] == 15000 / 1000.0
        assert limited[uid]["unit_of_measurement"] == "W"
        assert limited[uid]["write_factor"] == 1000 / 15000
        assert limited[uid]["read_factor"] == 15000 / 1000


def test_rated_power_of_the_model_wins(models):
    assert models.rated_power("sun12k_sg05lp3") == 12000
    # Left over from a 12K after the model was changed.
    assert models.rated_power("sun15k_sg05lp3", 12000) == 15000


def test_remote_power_scaling_uses_selected_model_rated_power(models, controls):
    rated_power = models.rated_power("sun15k_sg05lp3", 12000)
    watt_controls = models.apply_remote_power_unit(
        controls, "watt", rated_power, models.WATT_STEP_POLICY_REJECT
    )
    by_uid = _by_uid(watt_controls)

    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        assert by_uid[uid]["step"] == 15
        assert by_uid[uid]["write_factor"] == 1000 / 15000
        assert by_uid[uid]["read_factor"] == 15000 / 1000


@pytest.mark.parametrize("configured", [None, "", 0, 100, 999, 100001, "abc"])
def test_generic_model_has_no_guessed_rated_power(models, configured):
    assert models.rated_power("sun_sg04lp3_3ph", configured) is None


def test_generic_model_uses_configured_rated_power(models):
    assert models.rated_power("sun_sg04lp3_3ph", 8000) == 8000


def test_watts_without_rated_power_stay_in_percent(models, controls):
    assert models.apply_remote_power_unit(controls, "watt", None) == controls


def test_percent_is_the_default_unit(models):
    from deye_modbus.const import DEFAULT_REMOTE_POWER_UNIT

    # Existing automations write percent; an update must not turn 90 % into 90 W.
    assert DEFAULT_REMOTE_POWER_UNIT == "percent"


def test_only_three_phase_models_have_remote_power(models, single_phase_controls):
    uids = set(_by_uid(single_phase_controls))
    assert not uids & set(models._REMOTE_POWER_CONTROLS)
    assert models.has_remote_power("sun_sg04lp3_3ph")
    assert not models.has_remote_power("sun_sg05lp1_1ph")


def test_remote_power_percent_mode_keeps_map_scaling(models, controls):
    limited = models.apply_remote_power_unit(controls, "percent", 15000)
    by_uid = _by_uid(limited)
    for uid in ("remote_battery_constant_power", "remote_setting_inv_output_power_3phase"):
        assert by_uid[uid]["unit_of_measurement"] == "%"
        assert by_uid[uid]["min"] == -120
        assert by_uid[uid]["max"] == 120
        assert by_uid[uid]["write_factor"] == 10


def test_remote_power_unit_rejects_unknown_mode(models, controls):
    with pytest.raises(ValueError, match="Unsupported remote power unit"):
        models.apply_remote_power_unit(controls, "unknown", 12000)
