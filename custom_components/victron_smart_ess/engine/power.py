"""Grid setpoint calculation with installation limits.

A grid setpoint is a target for *net grid power* (positive = import, negative = export).
It is not the battery power: with an 8,000 W charge setpoint the battery charges with
roughly ``8,000 W + PV - household load``. Victron's own DVCC/BMS limits stay in charge
of the real battery current.
"""

from __future__ import annotations

from .settings import InstallationLimits, Settings

# Above a lowered solar target by more than this (SoC %) the battery is not held: using
# energy makes room for the expected sun.
HOLD_ABOVE_TARGET = 2.0


def _cap(value: int, *limits: int) -> int:
    for limit in limits:
        if limit > 0:
            value = min(value, limit)
    return max(value, 0)


def charge_setpoint(price: float | None, settings: Settings, limits: InstallationLimits) -> int:
    """Import setpoint for charging, using the configured negative price tiers."""
    power = settings.charge_power_w
    if price is not None:
        for tier in settings.charge_power_tiers:
            if price <= tier.max_price:
                power = max(power, tier.power_w)
    return _cap(int(power), limits.max_charge_power_w, limits.max_grid_import_w)


def battery_charge_w(
    price: float | None,
    settings: Settings,
    limits: InstallationLimits,
    bms_w: int | None = None,
) -> int:
    """Expected battery charge power: the charge setpoint minus the household use.

    The grid setpoint is a target for net grid power, so the house takes its share first.
    ``bms_w`` is the charge power the BMS allows (CCL x battery voltage), if it is lower.
    Used for planning (energy per quarter, SoC forecast) only, never as a setpoint.
    """
    power = max(charge_setpoint(price, settings, limits) - settings.charge_house_load_w, 0)
    return min(power, bms_w) if bms_w is not None else power


def sell_setpoint(settings: Settings, limits: InstallationLimits) -> int:
    """Export setpoint (negative) for selling."""
    power = _cap(int(settings.sell_power_w), limits.max_discharge_power_w, limits.max_grid_export_w)
    return -power


def hold_setpoint(rest_power_w: float, settings: Settings, limits: InstallationLimits) -> int:
    """Setpoint at which the battery rests: the grid supplies what the house uses now.

    Rounded to 10 W, and never below the normal setpoint so solar surplus is still stored.
    """
    return clamp_setpoint(max(round(rest_power_w / 10) * 10, settings.normal_setpoint_w), limits)


def clamp_setpoint(value: int, limits: InstallationLimits) -> int:
    """Final safety clamp applied to every setpoint before it is written."""
    if value > 0:
        return _cap(value, limits.max_grid_import_w, limits.max_charge_power_w)
    if value < 0:
        return -_cap(-value, limits.max_grid_export_w, limits.max_discharge_power_w)
    return 0
