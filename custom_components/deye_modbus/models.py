"""Supported Deye inverter models and their bundled register maps.

Each entry maps a model key (stored in the config entry) to the YAML register
map that ships inside ``maps/`` and to device metadata shown in Home Assistant.

Adding a new inverter is a matter of dropping a new ``maps/<file>.yaml`` and
registering it here - no code changes required.

Models that share a register map can still differ in their ratings. The
optional ``limits`` entry overrides the ``max`` of individual number controls
(keyed by the control's ``unique_id``) so the sliders and boxes match the
inverter's datasheet. Entity IDs never depend on the model.

This module must not import Home Assistant: the tests load it on its own.
"""
from __future__ import annotations
from decimal import Decimal
from typing import Any, Final

from .const import (
    DEFAULT_WATT_STEP_POLICY, MAX_RATED_POWER, MIN_RATED_POWER,
    REMOTE_POWER_UNIT_PERCENT, REMOTE_POWER_UNIT_WATT,
    WATT_STEP_POLICY_REJECT, WATT_STEP_POLICY_ROUND, WATT_STEP_POLICY_ROUND_DOWN,
    WATT_STEP_POLICIES,
)

# Three-phase low-voltage hybrid protocol (device type 0x0500).
# The SUN-*K-SG04LP3 / SG05LP3 families share the same Modbus register map.
_THREE_PHASE_MAP: Final = "sun_3ph_hybrid.yaml"

# Single-phase low-voltage hybrid protocol (device type 0x0003), shared by the
# SUN-*K-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1 families.
_SINGLE_PHASE_MAP: Final = "sun_1ph_hybrid.yaml"

# Deye SUN-EVSE EV chargers (device type 0x0904).
_CHARGER_MAP: Final = "sun_evse.yaml"

# Number controls that hold a battery current (A).
_BATTERY_CURRENT_CONTROLS: Final = (
    "batt_max_charge_current",
    "batt_max_discharge_current",
    "grid_charge_current",
    "gen_charge_current",
)

# Number controls that hold an AC-side power (W).
_AC_POWER_CONTROLS: Final = (
    "max_grid_output_power",
    "grid_peak_shaving_power",
    "gen_peak_shaving_power",
    "gen_min_solar_power",
    *(f"tou_power_{slot}" for slot in range(1, 7)),
)

# Register 340 ("Max Solar Power") is a PV-side power (W).
_PV_POWER_CONTROL: Final = "max_sell_power"


def _sg05lp3_limits(current_a: int, ac_power_w: int | None = None, pv_power_w: int | None = None) -> dict[str, float]:
    """Build the control limits for one SUN-*K-SG05LP3-EU-SM2 model.

    ``current_a`` is the datasheet's max battery charge/discharge current.
    The power limits are only given where the shared map's 16000 W ceiling is
    too low; the smaller models keep that ceiling.
    """
    limits: dict[str, float] = {uid: current_a for uid in _BATTERY_CURRENT_CONTROLS}
    if ac_power_w is not None:
        limits.update({uid: ac_power_w for uid in _AC_POWER_CONTROLS})
    if pv_power_w is not None:
        limits[_PV_POWER_CONTROL] = pv_power_w
    return limits


def _sg05lp3(size: str, limits: dict[str, float]) -> dict[str, Any]:
    return {
        "label": f"Deye SUN-{size}-SG05LP3 (3-phase hybrid)",
        "map": _THREE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": f"SUN-{size}-SG05LP3",
        "limits": limits,
        "rated_power": int(size.rstrip("K")) * 1000,
    }


# Battery currents from the Deye SUN-3..12K-SG05LP3-EU-SM2 and
# SUN-14..20K-SG05LP3-EU-SM2 datasheets (charge and discharge are equal).
# The 15K takes 24 kW of PV and up to 25 A per phase from the grid
# (25 A x 3 x 230 V = 17.25 kW), so its power ceilings are raised.
MODELS: Final[dict[str, dict[str, Any]]] = {
    "sun5k_sg05lp3": _sg05lp3("5K", _sg05lp3_limits(120)),
    "sun6k_sg05lp3": _sg05lp3("6K", _sg05lp3_limits(135)),
    "sun8k_sg05lp3": _sg05lp3("8K", _sg05lp3_limits(190)),
    "sun10k_sg05lp3": _sg05lp3("10K", _sg05lp3_limits(210)),
    # The default; existing installs store this key, so it must not change.
    "sun12k_sg05lp3": _sg05lp3("12K", _sg05lp3_limits(240)),
    "sun15k_sg05lp3": _sg05lp3("15K", _sg05lp3_limits(280, ac_power_w=18000, pv_power_w=24000)),
    "sun_sg05lp3_3ph": {
        "label": "Deye SUN-5/6/8/10/12K-SG05LP3 (3-phase hybrid, generic)",
        "map": _THREE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": "SUN-xxK-SG05LP3",
    },
    "sun_sg04lp3_3ph": {
        "label": "Deye SUN-5/6/8/10/12K-SG04LP3 (3-phase hybrid)",
        "map": _THREE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": "SUN-xxK-SG04LP3",
    },
    # Single-phase low-voltage hybrids (device type 0x0003) use a different
    # register layout. Experimental: not yet verified on a real inverter.
    "sun_sg05lp1_1ph": {
        "label": "Deye SUN-xK-SG05LP1 (1-phase hybrid, experimental)",
        "map": _SINGLE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": "SUN-xK-SG05LP1",
    },
    "sun_sg04lp1_1ph": {
        "label": "Deye SUN-xK-SG04LP1 (1-phase hybrid, experimental)",
        "map": _SINGLE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": "SUN-xK-SG04LP1",
    },
    "sun_sg03lp1_1ph": {
        "label": "Deye SUN-xK-SG03LP1 (1-phase hybrid, experimental)",
        "map": _SINGLE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": "SUN-xK-SG03LP1",
    },
    "sun_sg01lp1_1ph": {
        "label": "Deye SUN-xK-SG01LP1 (1-phase hybrid, experimental)",
        "map": _SINGLE_PHASE_MAP,
        "manufacturer": "Deye",
        "model": "SUN-xK-SG01LP1",
    },
    # EV chargers: a device of their own, connected through their own logger.
    # Reverse-engineered registers, so control is opt-in (see charger.py).
    # Currents and phases are those of the Deye manual.
    "sun_evse11k01": {
        "label": "Deye SUN-EVSE11K01 (EV charger, experimental)",
        "map": _CHARGER_MAP,
        "manufacturer": "Deye",
        "model": "SUN-EVSE11K01",
        "max_current": 16,
        "phases": (3,),
        "kind": "charger",
    },
    "sun_evse22k01": {
        "label": "Deye SUN-EVSE22K01 (EV charger, experimental)",
        "map": _CHARGER_MAP,
        "manufacturer": "Deye",
        "model": "SUN-EVSE22K01",
        "max_current": 32,
        "phases": (3, 1),
        "kind": "charger",
    },
}

DEFAULT_MODEL: Final = "sun12k_sg05lp3"


def is_charger(key: str | None) -> bool:
    """Whether the model is an EV charger rather than an inverter."""
    return get_model(key).get("kind") == "charger"


def charger_phases(key: str | None, wanted: Any) -> int:
    """The configured number of phases, if the charger model supports it."""
    supported = get_model(key)["phases"]
    try:
        return int(wanted) if int(wanted) in supported else supported[0]
    except (TypeError, ValueError):
        return supported[0]


def model_options(like: str | None = None) -> dict[str, str]:
    """Return {key: label} for the model dropdown.

    With ``like`` only models of the same kind (inverter or charger) are
    offered: an existing entry cannot turn into a different device.
    """
    return {
        key: cfg["label"] for key, cfg in MODELS.items()
        if like is None or is_charger(key) == is_charger(like)
    }


def get_model(key: str | None) -> dict[str, Any]:
    """Return the model config, falling back to the default model."""
    return MODELS.get(key or DEFAULT_MODEL, MODELS[DEFAULT_MODEL])


def apply_model_limits(controls: list[dict[str, Any]], key: str | None) -> list[dict[str, Any]]:
    """Return the controls with the model's ``max`` overrides applied.

    The input list and its dicts are left untouched; only controls that get a
    new limit are copied.
    """
    limits = get_model(key).get("limits") or {}
    if not limits:
        return list(controls)
    result: list[dict[str, Any]] = []
    for control in controls:
        new_max = limits.get(control.get("unique_id"))
        if new_max is not None and control.get("type") in ("number", "number32"):
            control = {**control, "max": new_max}
        result.append(control)
    return result


_REMOTE_POWER_CONTROLS: Final = (
    "remote_battery_constant_power",
    "remote_setting_inv_output_power_3phase",
)


def has_remote_power(key: str | None) -> bool:
    """Whether the model's register map has the remote power setpoints."""
    return get_model(key)["map"] == _THREE_PHASE_MAP


def rated_power(key: str | None, configured: Any = None) -> int | None:
    """Rated power in W: the model's own, else the configured one, else None.

    The model wins, so a value left over from another model cannot change the
    scale of the setpoints.
    """
    known = get_model(key).get("rated_power")
    if known is not None:
        return known
    try:
        value = int(configured)
    except (TypeError, ValueError):
        return None
    return value if MIN_RATED_POWER <= value <= MAX_RATED_POWER else None


def apply_rated_power(controls: list[dict[str, Any]], rated_power_w: int) -> list[dict[str, Any]]:
    """Expose the remote percentage setpoints as watts of the rated power."""
    limit_w = round(rated_power_w * 1.2)
    result: list[dict[str, Any]] = []
    for control in controls:
        if control.get("unique_id") in _REMOTE_POWER_CONTROLS:
            control = {
                **control,
                "min": -limit_w,
                "max": limit_w,
                "step": rated_power_w / 1000.0,
                # The register holds 0.1 % of the rated power.
                "write_factor": 1000.0 / rated_power_w,
                "read_factor": rated_power_w / 1000.0,
                "unit_of_measurement": "W",
            }
        result.append(control)
    return result


def watt_value_to_register(
    watts: float,
    watts_per_register_step: float,
    policy: str,
) -> int:
    """Convert watts to a register value using the selected step policy."""
    steps = Decimal(str(watts)) / Decimal(str(watts_per_register_step))
    if policy == WATT_STEP_POLICY_ROUND_DOWN:
        return int(steps)
    if policy == WATT_STEP_POLICY_REJECT:
        if steps != steps.to_integral_value():
            raise ValueError("Watt value is not aligned to a register step")
        return int(steps)
    if policy == WATT_STEP_POLICY_ROUND:
        return int(steps.to_integral_value(rounding="ROUND_HALF_UP"))
    raise ValueError(f"Unsupported watt step policy: {policy!r}")


def apply_remote_power_unit(
    controls: list[dict[str, Any]],
    unit: str,
    rated_power_w: int | None,
    watt_step_policy: str = DEFAULT_WATT_STEP_POLICY,
) -> list[dict[str, Any]]:
    """Apply the selected unit; without a rated power the setpoints stay in %."""
    if unit == REMOTE_POWER_UNIT_WATT:
        if rated_power_w is None:
            return list(controls)
        result = apply_rated_power(controls, rated_power_w)
        if watt_step_policy not in WATT_STEP_POLICIES:
            raise ValueError(f"Unsupported watt step policy: {watt_step_policy!r}")
        if watt_step_policy == WATT_STEP_POLICY_REJECT:
            return [
                {**control, "watt_step_policy": watt_step_policy}
                if control.get("unique_id") in _REMOTE_POWER_CONTROLS
                else control
                for control in result
            ]
        if watt_step_policy in (WATT_STEP_POLICY_ROUND_DOWN, WATT_STEP_POLICY_ROUND):
            result = [
                {
                    **control,
                    "step": 1,
                    "watt_step_policy": watt_step_policy,
                }
                if control.get("unique_id") in _REMOTE_POWER_CONTROLS
                else control
                for control in result
            ]
        return result
    if unit == REMOTE_POWER_UNIT_PERCENT:
        return list(controls)
    raise ValueError(f"Unsupported remote power unit: {unit!r}")
