"""Keeping a full battery in cheap quarters, and an honest value for topping up.

The prices are two real winter days: on 24 December the battery was full before the
cheapest hours, supplied the house during them and was refilled at a higher price; on
20 December it charged although the real gain was below the minimum.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pytest

from custom_components.victron_smart_ess.engine.consumption import Expected
from custom_components.victron_smart_ess.engine.decision import DecisionInput, decide
from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan
from custom_components.victron_smart_ess.engine.settings import ControlMode, Horizon, Strategy
from custom_components.victron_smart_ess.safety.checks import SafetyResult

from .helpers import AMS, day_slots, limits, settings

DEC_24 = date(2026, 12, 24)
DEC_20 = date(2026, 12, 20)
# fmt: off
PRICES_24 = [
    0.1536, 0.1646, 0.1545, 0.1514, 0.1852, 0.1734, 0.1645, 0.1551, 0.1671, 0.162, 0.1514, 0.1513,
    0.1514, 0.1514, 0.1514, 0.1514, 0.1472, 0.1484, 0.1437, 0.1408, 0.143, 0.1457, 0.1479, 0.1514,
    0.1785, 0.1874, 0.1804, 0.1929, 0.2019, 0.2201, 0.2348, 0.2489, 0.2618, 0.2676, 0.2696, 0.2758,
    0.2805, 0.2856, 0.2826, 0.2823, 0.2745, 0.2737, 0.2747, 0.2591, 0.2674, 0.2592, 0.2527, 0.2518,
    0.2506, 0.2439, 0.2459, 0.2481, 0.2447, 0.2499, 0.2572, 0.264, 0.2542, 0.2585, 0.265, 0.2821,
    0.2658, 0.2815, 0.2966, 0.3005, 0.2834, 0.3003, 0.3048, 0.3129, 0.3054, 0.3061, 0.3062, 0.3055,
    0.3044, 0.3019, 0.3003, 0.2981, 0.3003, 0.2958, 0.2986, 0.2969, 0.3024, 0.2992, 0.3003, 0.2983,
    0.2987, 0.297, 0.2993, 0.2939, 0.2977, 0.2982, 0.3023, 0.2981, 0.2962, 0.2941, 0.2932, 0.2832,
]
PRICES_20 = [
    0.3071, 0.3112, 0.303, 0.2985, 0.2989, 0.2961, 0.2983, 0.2937, 0.2973, 0.2984, 0.301, 0.2988,
    0.297, 0.2971, 0.2971, 0.2971, 0.2952, 0.294, 0.294, 0.2947, 0.2982, 0.2949, 0.2959, 0.2954,
    0.2938, 0.2974, 0.3024, 0.3073, 0.3016, 0.3055, 0.308, 0.3155, 0.3112, 0.3199, 0.3226, 0.327,
    0.3301, 0.3239, 0.3249, 0.3242, 0.3353, 0.3361, 0.3323, 0.3349, 0.3376, 0.337, 0.3338, 0.3361,
    0.3367, 0.3345, 0.3357, 0.3439, 0.3408, 0.3328, 0.3331, 0.3352, 0.3369, 0.3394, 0.3486, 0.3679,
    0.358, 0.3699, 0.3685, 0.3818, 0.372, 0.3746, 0.3888, 0.3942, 0.3894, 0.3895, 0.3927, 0.3951,
    0.3992, 0.3943, 0.386, 0.3857, 0.3844, 0.3814, 0.3922, 0.3882, 0.3947, 0.381, 0.375, 0.3644,
    0.3778, 0.3662, 0.3615, 0.353, 0.3665, 0.3596, 0.3535, 0.3399, 0.3535, 0.3372, 0.334, 0.3241,
]
# fmt: on


def owner_settings(**kw):
    base = {
        "strategy": Strategy.MAX_SELF_CONSUMPTION,
        "horizon": Horizon.ROLLING,
        "battery_wear_cost": 0.01,
        "auto_sell": False,
        "solar_charging": True,
    }
    return settings(**{**base, **kw})


def plan_at(day, prices, at, soc, *, solar=2.0, load=None, **kw):
    s = owner_settings(**kw)
    now = datetime.combine(day, at, AMS)
    plan = build_plan(
        PlanInput(
            day_slots(day, prices),
            s,
            limits(),
            now,
            AMS,
            soc=soc,
            solar_kwh={day: solar},
            expected_load=load or {},
        )
    )
    return plan, s, now


def decide_at(planned, soc, *, rest=1650.0, lim=None):
    plan, s, now = planned
    return decide(
        DecisionInput(plan, s, lim or limits(), SafetyResult([]), now, soc, rest_power_w=rest)
    )


def charges(plan):
    return [s for s in plan.slots if s.action is Action.CHARGE and not s.past]


# ----------------------------------------------------------------- holding
@pytest.mark.parametrize("at", [time(4, 0), time(4, 50), time(5, 50)])
@pytest.mark.parametrize("soc", [92.0, 95.0, 100.0])
def test_full_battery_is_kept_in_the_cheapest_quarters(at, soc):
    d = decide_at(plan_at(DEC_24, PRICES_24, at, soc), soc)
    assert d.action is Action.IDLE and d.hold and d.active
    assert d.setpoint_w == 1650 and d.reason == "holding_battery"
    assert d.controller == "victron_smart_ess"


def test_battery_supplies_the_house_again_after_the_cheap_quarters():
    d = decide_at(plan_at(DEC_24, PRICES_24, time(6, 20), 100.0), 100.0)
    assert not d.hold and not d.active and d.setpoint_w == -30


def test_unknown_house_use_keeps_the_normal_setpoint():
    d = decide_at(plan_at(DEC_24, PRICES_24, time(4, 0), 100.0), 100.0, rest=None)
    assert not d.hold and d.setpoint_w == -30 and d.reason == "max_soc_reached"


def test_solar_surplus_still_charges_a_held_battery():
    d = decide_at(plan_at(DEC_24, PRICES_24, time(4, 0), 95.0), 95.0, rest=-2000.0)
    assert not d.hold and d.setpoint_w == -30


def test_holding_respects_the_grid_limit():
    planned = plan_at(DEC_24, PRICES_24, time(4, 0), 100.0)
    assert (
        decide_at(planned, 100.0, rest=9000.0, lim=limits(max_grid_import_w=5000)).setpoint_w
        == 5000
    )


def test_battery_below_the_restart_soc_charges_instead_of_holding():
    d = decide_at(plan_at(DEC_24, PRICES_24, time(4, 0), 89.0), 89.0)
    assert d.action is Action.CHARGE and not d.hold


def test_room_for_the_sun_is_not_held():
    # Sunny day: the target is lowered. At the target the battery is kept; far above it
    # the house uses the battery, so the surplus fits.
    planned = plan_at(DEC_24, PRICES_24, time(4, 0), 50.0, solar=16.0)
    limit = planned[0].slot_at(planned[2]).charge_limit_soc
    assert limit is not None and limit < 90
    assert decide_at(planned, limit + 1).hold
    assert not decide_at(planned, limit + 5).hold


@pytest.mark.parametrize("mode", [ControlMode.OFF, ControlMode.NORMAL_ESS, ControlMode.FORCE_SELL])
def test_other_modes_never_hold(mode):
    planned = plan_at(DEC_24, PRICES_24, time(4, 0), 100.0, control_mode=mode)
    assert not decide_at(planned, 100.0).hold


def test_forecast_keeps_the_battery_full_while_holding():
    load = {s.start: Expected(house_w=1000.0, net_w=1000.0) for s in day_slots(DEC_24, PRICES_24)}
    plan, _, _ = plan_at(DEC_24, PRICES_24, time(4, 0), 100.0, load=load)
    level = {t.astimezone(AMS).time(): v for t, v in plan.soc_forecast}
    assert level[time(6, 0)] == 100.0 and level[time(8, 0)] < 95.0


# -------------------------------------------------------------- fair value
@pytest.mark.parametrize("horizon", [Horizon.ROLLING, Horizon.CALENDAR_DAY])
def test_fill_gain_counts_rejected_quarters(horizon):
    # Real gain at most 0.015 per kWh, below the minimum of 0.02.
    plan, _, _ = plan_at(DEC_20, PRICES_20, time(4, 16), 25.0, horizon=horizon)
    assert charges(plan) == []


def test_forecast_drains_when_the_grid_limit_is_too_low_to_hold():
    slots = day_slots(DEC_24, PRICES_24)
    load = {s.start: Expected(house_w=9000.0, net_w=9000.0) for s in slots}
    now = datetime.combine(DEC_24, time(4, 0), AMS)
    plan = build_plan(
        PlanInput(
            slots,
            owner_settings(),
            limits(max_grid_import_w=5000),
            now,
            AMS,
            soc=95.0,
            solar_kwh={DEC_24: 2.0},
            expected_load=load,
        )
    )
    # 4 kW for a quarter from a 32 kWh battery, after the one-way loss
    assert plan.soc_forecast[1][1] == pytest.approx(95 - 1 / 0.9**0.5 / 32 * 100, abs=0.1)


def test_kept_battery_is_not_topped_up_at_the_morning_price():
    # The night of 24 December from a full battery on, with a house that uses 1.5 kW:
    # before, it dropped to 89 % during the cheapest hours and charged again from 06:00.
    soc, last = 100.0, Action.IDLE
    start = datetime.combine(DEC_24, time(3, 56), AMS)
    seen = {}
    for minute in range(0, 6 * 60, 2):
        now = start + timedelta(minutes=minute)
        plan, s, _ = plan_at(DEC_24, PRICES_24, now.time(), soc)
        d = decide(
            DecisionInput(
                plan, s, limits(), SafetyResult([]), now, soc, last_action=last, rest_power_w=1500.0
            )
        )
        last = d.action
        soc += (d.setpoint_w - 1500) / 30 / 320  # % per 2 minutes of a 32 kWh battery
        seen[now.time()] = (d.action, soc)
    assert all(action is Action.IDLE for action, _ in seen.values())
    assert seen[time(5, 58)][1] == pytest.approx(100.0, abs=0.1)
