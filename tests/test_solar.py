"""Solar-aware grid charging: forecast parsing, daily target, planner and decision."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest

from custom_components.victron_smart_ess.engine.decision import DecisionInput, decide
from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan, slot_key
from custom_components.victron_smart_ess.engine.settings import (
    Settings,
    Strategy,
    validate_settings,
)
from custom_components.victron_smart_ess.engine.solar import charge_target
from custom_components.victron_smart_ess.providers.solar import SOLAR_MAX_AGE_S, parse_solar_kwh
from custom_components.victron_smart_ess.safety.checks import SafetyResult

from .helpers import AMS, day_slots, limits, settings

DAY = date(2026, 12, 9)
TOMORROW = date(2026, 12, 10)
OK = SafetyResult([])


def winter_prices() -> list[float]:
    """Small spread, like a December day: the normal margin check (0.08) charges nothing."""
    prices = []
    for q in range(96):
        hour = q // 4
        if hour < 6:
            prices.append(0.30)
        elif hour < 16:
            prices.append(0.36)
        elif hour < 21:
            prices.append(0.397)
        else:
            prices.append(0.35)
    return prices


def plan_for(
    prices, solar=None, *, soc=20.0, now=None, overrides=None, day=DAY, bms_charge_w=None, **kw
):
    kw.setdefault("strategy", Strategy.MAX_SELF_CONSUMPTION)
    s = settings(**kw)
    now = now or datetime.combine(day, time(0, 5), AMS)
    return build_plan(
        PlanInput(
            prices=day_slots(day, prices),
            settings=s,
            limits=limits(),
            now=now,
            tz=AMS,
            overrides=overrides or {},
            soc=soc,
            solar_kwh=solar or {},
            bms_charge_w=bms_charge_w,
        )
    )


def charges(plan):
    return [s for s in plan.slots if s.action is Action.CHARGE]


# ------------------------------------------------------------------ parsing
@pytest.mark.parametrize(
    ("state", "unit", "expected"),
    [
        ("12.5", "kWh", 12.5),
        ("12500", "Wh", 12.5),
        ("0.0125", "MWh", 12.5),
        ("3", None, 3.0),
        ("0", "kWh", 0.0),
    ],
)
def test_parse_solar_units(state, unit, expected):
    assert parse_solar_kwh(state, unit, 60) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("state", "unit", "age"),
    [
        ("unknown", "kWh", 60),
        ("unavailable", "kWh", 60),
        (None, "kWh", 60),
        ("abc", "kWh", 60),
        ("-1", "kWh", 60),
        ("nan", "kWh", 60),
        ("5", "W", 60),
        ("5", "kWh", SOLAR_MAX_AGE_S + 1),
    ],
)
def test_parse_solar_rejects_missing_invalid_and_stale(state, unit, age):
    assert parse_solar_kwh(state, unit, age) is None


# ------------------------------------------------------------------- target
def test_target_dark_day_charges_to_maximum():
    t = charge_target(3.0, Settings(), limits())
    assert t.soc == 95.0 and t.reason == "little_sun" and not t.lowered


def test_target_sunny_day_leaves_room_for_surplus():
    # 14 kWh expected - 6 kWh daytime use = 8 kWh surplus = 25 % of 32 kWh
    t = charge_target(14.0, Settings(), limits())
    assert t.soc == 70.0 and t.reason == "sun_expected" and t.lowered
    assert t.surplus_kwh == 8.0


def test_target_never_below_minimum():
    t = charge_target(60.0, Settings(), limits())
    assert t.soc == 30.0


def test_target_unknown_forecast_keeps_maximum():
    t = charge_target(None, Settings(), limits())
    assert t.soc == 95.0 and t.reason == "solar_unknown" and not t.lowered


def test_target_unknown_capacity_keeps_maximum():
    t = charge_target(20.0, Settings(), limits(battery_capacity_kwh=0))
    assert t.reason == "solar_unknown"


def test_validation_rejects_minimum_above_maximum():
    s = settings(solar_charging=True, solar_min_charge_soc=96.0)
    assert "solar_min_above_max" in validate_settings(s)


# ------------------------------------------------------------------ planner
def test_feature_off_keeps_todays_behaviour():
    plan = plan_for(winter_prices(), {DAY: 2.0})
    assert charges(plan) == []
    assert plan.days[0].charge_target_soc is None
    assert all(s.charge_limit_soc is None for s in plan.slots)


def test_dark_winter_day_fills_cheapest_quarters_to_target():
    plan = plan_for(winter_prices(), {DAY: 2.0, TOMORROW: 2.0}, solar_charging=True)
    filled = charges(plan)
    assert filled, "low solar should plan grid charging"
    assert all("charge_target_fill" in s.reasons for s in filled)
    assert all(s.buy == 0.30 for s in filled)
    # 32 kWh * (95 - 20) % = 24 kWh; (8 - 1 kW house) * 0.25 h * 0.9 = 1.575 kWh per
    # quarter -> 16
    assert len(filled) == 16
    day = plan.days[0]
    assert day.charge_target_soc == 95.0
    assert day.charge_target_reason == "little_sun"
    assert day.expected_solar_kwh == 2.0
    assert all(s.charge_limit_soc is None for s in filled)


def test_fill_never_charges_at_a_loss():
    # Flat price: charging now (0.30 / 0.9) costs more than buying later (0.30).
    plan = plan_for([0.30] * 96, {DAY: 0.0}, solar_charging=True)
    assert charges(plan) == []


def morning_after_prices() -> list[float]:
    """A dark day after the cheap night: the rest of the day only breaks even."""
    return [0.26 if q < 40 else 0.315 if q < 48 else 0.36 for q in range(96)]


def test_fill_skips_quarters_that_only_break_even():
    # 10:05, battery still below target: 0.315 / 0.9 = 0.35 vs ~0.356 later saves < 0.02
    now = datetime.combine(DAY, time(10, 5), AMS)
    plan = plan_for(morning_after_prices(), {DAY: 2.2}, solar_charging=True, soc=60.0, now=now)
    assert charges(plan) == []
    assert plan.days[0].charge_target_reason == "little_sun"


def test_fill_minimum_gain_is_a_setting():
    now = datetime.combine(DAY, time(10, 5), AMS)
    plan = plan_for(
        morning_after_prices(),
        {DAY: 2.2},
        solar_charging=True,
        soc=60.0,
        now=now,
        solar_fill_min_margin=0.0,
    )
    filled = charges(plan)
    assert filled and all("charge_target_fill" in s.reasons for s in filled)
    assert all(s.buy == 0.315 for s in filled)


def test_fill_keeps_cheap_night_quarters():
    # 0.30 / 0.9 = 0.333 vs ~0.36 later saves ~0.03: still worth it
    plan = plan_for(winter_prices(), {DAY: 2.0}, solar_charging=True)
    assert len(charges(plan)) == 16


@pytest.mark.parametrize(
    ("house_w", "quarters"),
    [(0, 14), (1000, 16), (2000, 18)],  # 24 kWh / ((8 kW - house) * 0.25 h * 0.9)
)
def test_fill_counts_on_household_use_while_charging(house_w, quarters):
    midnight = datetime.combine(DAY, time(0, 0), AMS)  # the first quarter counts in full
    plan = plan_for(
        winter_prices(),
        {DAY: 2.0},
        solar_charging=True,
        now=midnight,
        charge_house_load_w=house_w,
    )
    assert len(charges(plan)) == quarters
    # the setpoint itself never changes: the house load only shapes the plan
    assert all(s.power_w == 8000 for s in charges(plan))


def test_fill_plans_nothing_when_the_house_takes_the_whole_setpoint():
    plan = plan_for(winter_prices(), {DAY: 2.0}, solar_charging=True, charge_house_load_w=8000)
    assert charges(plan) == []


def test_soc_forecast_subtracts_household_use():
    def first_step(house_w):
        plan = plan_for(
            winter_prices(), {DAY: 2.0}, solar_charging=True, charge_house_load_w=house_w
        )
        return plan.soc_forecast[2][1] - plan.soc_forecast[1][1]  # first full quarter

    # one quarter: (8 - 1 kW) * 0.25 h * sqrt(0.9) / 32 kWh = 5.19 %
    assert first_step(1000) == pytest.approx(7 * 0.25 * 0.9**0.5 / 32 * 100, abs=0.1)
    assert first_step(0) > first_step(1000)


def test_fill_respects_auto_charge_and_strategy():
    off = plan_for(winter_prices(), {DAY: 0.0}, solar_charging=True, auto_charge=False)
    manual = plan_for(winter_prices(), {DAY: 0.0}, solar_charging=True, strategy=Strategy.MANUAL)
    assert charges(off) == [] and charges(manual) == []


def test_sunny_day_limits_self_use_charging():
    plan = plan_for(winter_prices(), {DAY: 14.0}, solar_charging=True, soc=20.0)
    filled = charges(plan)
    # target 70 %: 32 kWh * 50 % = 16 kWh / 1.575 kWh -> 11 quarters, each limited to 70 %
    assert len(filled) == 11
    assert all(s.charge_limit_soc == 70.0 for s in filled)
    assert plan.days[0].charge_target_reason == "sun_expected"
    # the SoC forecast stops at the target
    assert max(v for _, v in plan.soc_forecast) == pytest.approx(70.0)


def test_cheap_price_and_manual_charges_are_not_limited():
    prices = winter_prices()
    prices[8] = 0.05  # below the absolute cheap price
    manual_key = slot_key(datetime.combine(DAY, time(12, 0), AMS))
    plan = plan_for(prices, {DAY: 40.0}, solar_charging=True, overrides={manual_key: "charge"})
    cheap = plan.slots[8]
    manual = next(s for s in plan.slots if slot_key(s.start) == manual_key)
    assert cheap.action is Action.CHARGE and cheap.charge_limit_soc is None
    assert manual.action is Action.CHARGE and manual.charge_limit_soc is None
    limited = [s for s in charges(plan) if s.charge_limit_soc is not None]
    assert limited and all(s.charge_limit_soc == 30.0 for s in limited)


def test_missing_or_stale_forecast_falls_back_and_says_so():
    plan = plan_for(winter_prices(), {DAY: None}, solar_charging=True)
    assert charges(plan) == []
    assert "solar_forecast_unavailable" in plan.notes
    assert plan.days[0].charge_target_reason == "solar_unknown"
    assert plan.days[0].charge_target_soc == 95.0
    assert all(s.charge_limit_soc is None for s in plan.slots)


def test_today_uses_current_soc():
    full = plan_for(winter_prices(), {DAY: 0.0}, solar_charging=True, soc=94.0)
    assert len(charges(full)) == 1


def _winter_evening(soc, *, minute=2, charging=True, overrides=None, **kw):
    """Four quarters are left today and 23:00 is the dearest; from 81 % three are enough."""
    today = [0.36] * 92 + [0.20, 0.17, 0.16, 0.15]
    start = datetime.combine(DAY, time(23, 0), AMS)
    kw.setdefault("strategy", Strategy.MAX_SELF_CONSUMPTION)
    # a high normal margin: only the charge target plans these quarters
    return build_plan(
        PlanInput(
            prices=day_slots(DAY, today) + day_slots(TOMORROW, [0.36] * 96),
            settings=settings(solar_charging=True, min_margin=0.5, **kw),
            limits=limits(),
            now=start + timedelta(minutes=minute),
            tz=AMS,
            overrides=overrides or {},
            soc=soc,
            solar_kwh={DAY: 0.0, TOMORROW: None},
            charging_slot=start.astimezone(UTC) if charging else None,
        )
    )


def test_running_charge_quarter_is_finished_when_soc_rises():
    # Issue #45: at 80 % three quarters (4.725 kWh) no longer cover 4.8 kWh, at 81 % they do.
    assert _winter_evening(80.0, charging=False).slots[92].action is Action.CHARGE
    assert _winter_evening(81.0, charging=False).slots[92].action is Action.IDLE
    for soc in (80.0, 81.0, 80.0, 84.0):
        assert _winter_evening(soc).slots[92].action is Action.CHARGE


def test_running_charge_quarter_counts_only_the_time_left():
    # 82 %: 4.16 kWh needed. The last 3 minutes give 0.3 kWh, so all others stay planned.
    plan = _winter_evening(82.0, minute=12)
    assert [s.action for s in plan.slots[92:96]] == [Action.CHARGE] * 4


def test_running_charge_quarter_still_stops_at_target():
    s = settings(solar_charging=True)
    now = datetime.combine(DAY, time(23, 2), AMS)
    d = _decide(_winter_evening(95.0), s, 95.0, now, last=Action.CHARGE)
    assert d.action is Action.IDLE and d.reason == "max_soc_reached"
    # and it does not start again just below the target
    d = _decide(_winter_evening(94.0), s, 94.0, now, last=Action.IDLE)
    assert d.action is Action.IDLE and d.reason == "above_restart_soc"


def test_running_charge_quarter_ends_on_block_switch_or_price():
    key = slot_key(datetime.combine(DAY, time(23, 0), AMS))
    assert _winter_evening(81.0, overrides={key: "block"}).slots[92].action is Action.IDLE
    assert _winter_evening(81.0, auto_charge=False).slots[92].action is Action.IDLE
    assert _winter_evening(81.0, solar_fill_min_margin=0.2).slots[92].action is Action.IDLE


def test_past_quarters_are_never_filled():
    now = datetime.combine(DAY, time(12, 5), AMS)
    plan = plan_for(winter_prices(), {DAY: 0.0}, solar_charging=True, now=now)
    assert all(not s.past for s in charges(plan))


@pytest.mark.parametrize("dst_day", [date(2026, 3, 29), date(2026, 10, 25)])
def test_dst_days(dst_day):
    prices = winter_prices() + [0.35] * 4
    plan = plan_for(prices, {dst_day: 0.0}, solar_charging=True, day=dst_day)
    assert plan.days[0].charge_target_soc == 95.0
    assert len(charges(plan)) == 16


# ----------------------------------------------------------------- decision
def _decide(plan, s, soc, now, last=Action.IDLE):
    return decide(
        DecisionInput(
            plan=plan,
            settings=s,
            limits=limits(),
            safety=OK,
            now=now,
            soc=soc,
            current_buy=0.30,
            last_action=last,
        )
    )


def test_decision_stops_at_lowered_target():
    s = settings(strategy=Strategy.MAX_SELF_CONSUMPTION, solar_charging=True)
    now = datetime.combine(DAY, time(0, 20), AMS)
    plan = build_plan(
        PlanInput(
            day_slots(DAY, winter_prices()), s, limits(), now, AMS, soc=20.0, solar_kwh={DAY: 14.0}
        )
    )
    assert plan.slot_at(now).charge_limit_soc == 70.0
    assert _decide(plan, s, 20.0, now).action is Action.CHARGE
    stopped = _decide(plan, s, 70.0, now, last=Action.CHARGE)
    assert stopped.action is Action.IDLE and stopped.reason == "charge_target_reached"
    # hysteresis: same 5 % gap below the lowered target
    assert _decide(plan, s, 66.0, now).action is Action.IDLE
    assert _decide(plan, s, 64.9, now).action is Action.CHARGE


def test_stored_settings_without_solar_keys_keep_feature_off():
    old = Settings().to_dict()
    for key in (
        "solar_charging",
        "solar_daytime_use_kwh",
        "solar_min_charge_soc",
        "solar_fill_min_margin",
        "charge_house_load_w",
    ):
        old.pop(key)
    restored = Settings.from_dict(old)
    assert restored.solar_charging is False
    assert restored.solar_daytime_use_kwh == 6.0
    assert restored.solar_min_charge_soc == 30.0
    assert restored.solar_fill_min_margin == 0.02
    assert restored.charge_house_load_w == 1000


def test_validation_ignores_solar_minimum_while_feature_is_off():
    s = settings(
        max_charge_soc=20.0, restart_charge_soc=15.0, min_sell_soc=10.0, restart_sell_soc=15.0
    )
    assert validate_settings(s) == []
    s.solar_charging = True
    assert "solar_min_above_max" in validate_settings(s)


def test_large_hysteresis_gap_still_restarts_below_low_target():
    s = settings(
        strategy=Strategy.MAX_SELF_CONSUMPTION, solar_charging=True, restart_charge_soc=60.0
    )
    now = datetime.combine(DAY, time(0, 20), AMS)
    plan = build_plan(
        PlanInput(
            day_slots(DAY, winter_prices()),
            s,
            limits(),
            now,
            AMS,
            soc=10.0,
            solar_kwh={DAY: 40.0},
        )
    )
    assert plan.slot_at(now).charge_limit_soc == 30.0
    # gap 35 % is capped at half the 30 % target: restart below 15 %
    assert _decide(plan, s, 10.0, now).action is Action.CHARGE
    assert _decide(plan, s, 20.0, now).action is Action.IDLE
