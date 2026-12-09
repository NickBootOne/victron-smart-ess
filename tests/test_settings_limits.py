"""Settings vs. installation limits: powers above the limits are clamped, never rejected.

Regression: on an installation with a maximum charge power below the default
negative-price tiers (10/12 kW) every settings change failed with
``tier_power_above_limit``.
"""

from __future__ import annotations

from custom_components.victron_smart_ess.engine.power import (
    charge_setpoint,
    clamp_setpoint,
    sell_setpoint,
)
from custom_components.victron_smart_ess.engine.settings import Settings, validate_settings

from .helpers import limits

SMALL = limits(
    max_charge_power_w=8000,
    max_discharge_power_w=3000,
    max_grid_import_w=6000,
    max_grid_export_w=4000,
)


def test_default_settings_valid_on_small_installation() -> None:
    assert validate_settings(Settings(), SMALL) == []


def test_changes_allowed_with_powers_above_limits() -> None:
    s = Settings(charge_power_w=20000, sell_power_w=20000, simulation=False)
    assert validate_settings(s, SMALL) == []


def test_tier_power_is_clamped_to_limits() -> None:
    s = Settings()
    # -0.20 EUR/kWh hits the 12 kW tier; import limit 6000 W and charge limit 8000 W apply
    assert charge_setpoint(-0.20, s, SMALL) == 6000
    assert charge_setpoint(-0.20, s, limits(max_charge_power_w=8000)) == 8000


def test_sell_power_is_clamped_to_limits() -> None:
    assert sell_setpoint(Settings(sell_power_w=5000), SMALL) == -3000


def test_final_clamp_both_directions() -> None:
    assert clamp_setpoint(12000, SMALL) == 6000
    assert clamp_setpoint(-12000, SMALL) == -3000
