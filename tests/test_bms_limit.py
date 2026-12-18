"""The charge power the BMS allows limits the planned energy per quarter (issue #20)."""

from __future__ import annotations

import pytest

from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import BMS_TAPER_SOC

from .test_solar import DAY, plan_for, winter_prices

DARK = {DAY: 2.0}


def charges(plan):
    return [s for s in plan.slots if s.action is Action.CHARGE]


def test_lower_bms_limit_plans_more_quarters():
    normal = plan_for(winter_prices(), DARK, solar_charging=True)
    # 24 kWh needed; 3.5 kW * 0.25 h * 0.9 = 0.7875 kWh per quarter would need 31
    # quarters, but only the 24 cheap night quarters (0.30) are worth charging.
    limited = plan_for(winter_prices(), DARK, solar_charging=True, bms_charge_w=3500)
    assert len(charges(normal)) == 16
    assert len(charges(limited)) == 24
    assert all(s.buy == 0.30 for s in charges(limited))
    small = plan_for(winter_prices(), DARK, soc=70.0, solar_charging=True, bms_charge_w=3500)
    # 32 kWh * 25 % = 8 kWh -> 11 quarters instead of 6 at the normal 1.575 kWh
    assert len(charges(small)) == 11
    assert "bms_charge_limit" in limited.notes
    assert "bms_charge_limit" not in normal.notes
    # the setpoint itself is not changed: Victron and the BMS limit the real current
    assert all(s.power_w == 8000 for s in charges(limited))


def test_soc_forecast_follows_the_bms_limit():
    plan = plan_for(winter_prices(), DARK, solar_charging=True, bms_charge_w=3500)
    step = plan.soc_forecast[2][1] - plan.soc_forecast[1][1]  # first full quarter
    assert step == pytest.approx(3.5 * 0.25 * 0.9**0.5 / 32 * 100, abs=0.1)


@pytest.mark.parametrize("bms_w", [None, 0, 20000])
def test_unknown_blocked_or_higher_limit_keeps_the_plan(bms_w):
    plan = plan_for(winter_prices(), DARK, solar_charging=True, bms_charge_w=bms_w)
    assert len(charges(plan)) == 16
    assert "bms_charge_limit" not in plan.notes


@pytest.mark.parametrize("soc", [BMS_TAPER_SOC, 99.0, None])
def test_limit_near_full_or_at_unknown_soc_is_ignored(soc):
    # Near full the BMS lowers the current on purpose; that says nothing about later.
    plan = plan_for(winter_prices(), DARK, soc=soc, solar_charging=True, bms_charge_w=500)
    assert "bms_charge_limit" not in plan.notes
