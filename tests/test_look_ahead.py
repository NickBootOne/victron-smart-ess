"""Charge target over the next 24 hours instead of per calendar day (issue #47)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest

from custom_components.victron_smart_ess.engine.consumption import Expected
from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan, slot_key
from custom_components.victron_smart_ess.engine.settings import Horizon, Strategy

from .helpers import AMS, day_slots, limits, settings

DAY = date(2026, 12, 9)
TOMORROW = date(2026, 12, 10)
EVENING = time(21, 45)
# Today 0.18 from 21:45, tomorrow 0.15 until 06:00: worth waiting for.
TODAY_PRICES = [0.36] * 87 + [0.18] * 9
TOMORROW_PRICES = [0.15] * 24 + [0.36] * 72


def plan(
    soc=50.0,
    *,
    at=EVENING,
    day=DAY,
    today=TODAY_PRICES,
    tomorrow=TOMORROW_PRICES,
    solar=(0.0, 0.0),
    load_w=1000.0,
    overrides=None,
    charging_slot=None,
    until_full=False,
    taper=3,
    **kw,
):
    prices = day_slots(DAY, today) + (day_slots(TOMORROW, tomorrow) if tomorrow else [])
    values = {
        "strategy": Strategy.MAX_SELF_CONSUMPTION,
        "horizon": Horizon.ROLLING,
        "solar_charging": True,
        "min_margin": 0.5,  # only the charge target plans quarters
        "battery_floor_soc": 10.0,
        **kw,
    }
    return build_plan(
        PlanInput(
            prices=prices,
            settings=settings(**values),
            limits=limits(),
            now=datetime.combine(day, at, AMS),
            tz=AMS,
            overrides=overrides or {},
            soc=soc,
            solar_kwh=dict(zip((DAY, TOMORROW), solar, strict=True)),
            expected_load=(
                {} if load_w is None else {p.start: Expected(load_w, load_w) for p in prices}
            ),
            charging_slot=charging_slot,
            charge_until_full=until_full,
            taper_quarters=taper,
        )
    )


def charges(p, day=None):
    return [
        s
        for s in p.slots
        if s.action is Action.CHARGE and day in (None, s.start.astimezone(AMS).date())
    ]


def test_waits_for_cheaper_quarters_after_midnight():
    p = plan()
    assert charges(p, DAY) == []
    night = charges(p, TOMORROW)
    assert night and all(s.buy == 0.15 for s in night)
    assert all("charge_target_fill" in s.reasons and s.power_w == 8000 for s in night)
    # The use while waiting is included, so the target is still reached.
    assert max(level for _, level in p.soc_forecast) == pytest.approx(95.0, abs=0.1)


def test_calendar_day_still_fills_today():
    p = plan(horizon=Horizon.CALENDAR_DAY)
    assert len(charges(p, DAY)) == 9


@pytest.mark.parametrize("kw", [{"load_w": None}, {"consumption_planning": False}])
def test_does_not_wait_when_household_use_is_unknown(kw):
    assert len(charges(plan(**kw), DAY)) == 9


def test_does_not_wait_for_prices_or_sun_that_are_unknown():
    # Without any price for tomorrow the evening has no later value, as per calendar day.
    evening = [0.36] * 80 + [0.18] * 8 + [0.36] * 8
    ahead = plan(30.0, at=time(20, 0), today=evening, tomorrow=None)
    per_day = plan(30.0, at=time(20, 0), today=evening, tomorrow=None, horizon=Horizon.CALENDAR_DAY)
    assert charges(ahead, DAY)
    assert [s.action for s in ahead.slots] == [s.action for s in per_day.slots]
    assert len(charges(plan(tomorrow=[0.36] * 40 + [None] * 56), DAY)) == 9  # incomplete day
    assert len(charges(plan(solar=(0.0, None)), DAY)) == 9
    assert charges(plan(solar=(None, 0.0)), DAY) == []  # no target today: price only


def test_cheaper_evening_is_not_postponed():
    p = plan(today=[0.36] * 87 + [0.15] * 9, tomorrow=[0.18] * 24 + [0.36] * 72)
    assert len(charges(p, DAY)) == 9


def test_charges_a_little_earlier_when_the_battery_would_run_empty():
    # 12 % lasts half an hour above the 10 % floor; until midnight the house would pay 0.36.
    evening = [0.36] * 87 + [0.18, 0.18] + [0.36] * 7
    p = plan(12.0, today=evening)
    early = charges(p, DAY)
    assert 1 <= len(early) <= 2 and all(s.buy == 0.18 for s in early)
    assert charges(p, TOMORROW)
    # enough in the battery: no need to charge early
    assert charges(plan(50.0, today=evening), DAY) == []


def test_does_not_charge_early_when_that_costs_more_than_using_the_grid():
    # Empty battery, but the house pays the same 0.18 that charging would cost, plus losses.
    assert charges(plan(12.0), DAY) == []


def test_bridge_continues_after_midnight():
    # New day, tomorrow's prices are not known yet: the cheapest quarters start at 04:00.
    prices = [0.20, 0.20] + [0.36] * 14 + [0.15] * 8 + [0.36] * 72
    p = plan(12.0, at=time(0, 0), day=TOMORROW, tomorrow=prices, solar=(0.0, 0.0))
    planned = {s.start.astimezone(AMS).time(): s.buy for s in charges(p, TOMORROW)}
    assert time(0, 0) in planned and time(4, 0) in planned
    assert 0.36 not in planned.values()


def test_sunny_day_tomorrow_keeps_its_lower_target():
    p = plan(solar=(0.0, 14.0))  # tomorrow: 70 %
    night = charges(p)
    assert night and all(s.charge_limit_soc == 70.0 for s in night)
    # Never above it; the other cheap quarters keep the battery at 70 % for the dear hours.
    assert max(level for _, level in p.soc_forecast) == pytest.approx(70.0, abs=0.1)


def _limits_today(p):
    return {s.charge_limit_soc for s in charges(p, DAY)}


def test_cheap_evening_leaves_room_for_the_sun_of_tomorrow():
    # Today 95 %, tomorrow 70 %: the evening is cheaper than the night, but stops at 70 %.
    kw = {
        "today": [0.36] * 87 + [0.17] * 9,
        "tomorrow": [0.18] * 24 + [0.36] * 72,
        "solar": (0.0, 14.0),
        "load_w": 300.0,
    }
    assert _limits_today(plan(50.0, **kw)) == {70.0}
    above = plan(75.0, **kw)
    assert _limits_today(above) <= {70.0}
    assert max(level for _, level in above.soc_forecast) <= 75.0


def test_evening_may_charge_above_tomorrows_target_for_the_house():
    # 3 kW empties the battery from 70 % before the night: the house pays 0.40 by then.
    today = [0.36] * 56 + [0.17] * 8 + [0.40] * 32
    kw = {"at": time(14, 0), "today": today, "solar": (0.0, 14.0), "load_w": 3000.0}
    p = plan(60.0, **kw)
    assert None in _limits_today(p)  # up to the 95 % of today
    assert max(level for _, level in p.soc_forecast) > 75.0
    # and a running quarter keeps that limit when the plan is made again
    start = datetime.combine(DAY, time(14, 0), AMS).astimezone(UTC)
    again = plan(72.0, **{**kw, "at": time(14, 5)}, charging_slot=start)
    running = next(s for s in again.slots if s.start == start)
    assert running.action is Action.CHARGE and running.charge_limit_soc is None


def test_target_already_reached_today_is_not_raised_by_tomorrow():
    # Today stops at 70 %, tomorrow needs 95 %: today's quarters cannot add anything.
    p = plan(72.0, solar=(14.0, 0.0), today=[0.36] * 87 + [0.14001] * 9)
    assert charges(p, DAY) == [] and charges(p, TOMORROW)


def test_running_quarter_is_finished():
    start = datetime.combine(DAY, EVENING, AMS).astimezone(UTC)
    p = plan(at=time(21, 50), charging_slot=start)
    assert [s.start for s in charges(p, DAY)] == [start]


def test_blocked_quarters_and_auto_charge_are_respected():
    first = datetime.combine(TOMORROW, time(0, 0), AMS)
    keys = [slot_key(first + timedelta(minutes=15 * i)) for i in range(24)]
    assert charges(plan(overrides=dict.fromkeys(keys, "block")), TOMORROW) == []
    assert charges(plan(auto_charge=False)) == []


def test_unknown_soc_plans_as_before():
    assert len(charges(plan(None), DAY)) == 9


# ------------------------------------------------------------- charge until full


def test_until_full_waits_for_cheaper_quarters_after_midnight():
    p = plan(until_full=True)
    assert charges(p, DAY) == []
    night = charges(p, TOMORROW)
    assert night and all(s.buy == 0.15 and s.charge_limit_soc is None for s in night)
    assert max(level for _, level in p.soc_forecast) == 100.0
    assert p.days[1].charge_target_reason == "until_full"
    assert p.days[0].charge_target_reason != "until_full"  # nothing is charged today


def test_until_full_adds_the_last_phase_once():
    # Not planned as if the battery were empty: only what is needed, plus the last phase.
    none, three = (charges(plan(until_full=True, taper=n)) for n in (0, 3))
    assert len(three) == len(none) + 3
    # In the last phase itself only those quarters are left.
    assert len(charges(plan(100.0, until_full=True, at=time(0, 0), day=TOMORROW))) == 3


def test_until_full_counts_the_last_phase_after_recharging_what_the_house_used():
    # 100 % in the evening, but the house uses some while waiting for the night.
    p = plan(100.0, until_full=True)
    assert charges(p, DAY) == []
    # Two quarters recharge it, then the three of the last phase follow.
    assert _starts_full(p) == [False, False, True, True, True]


def _starts_full(p):
    """Per charge quarter whether the battery is full when it starts."""
    levels = dict(p.soc_forecast)  # by the end of the quarter
    return [levels.get(s.start, 0.0) >= 99.9 for s in charges(p)]


def test_until_full_does_not_count_quarters_that_recharge_after_a_discharge():
    # Two cheap quarters reach 100 %, the next cheap ones only come after a long discharge.
    p = plan(
        90.0,
        until_full=True,
        today=[0.36] * 87 + [0.15] * 2 + [0.18] * 7,
        tomorrow=[0.36] * 40 + [0.16] * 8 + [0.36] * 48,
    )
    assert _starts_full(p)[: len(charges(p, DAY))].count(True) >= 3


def test_until_full_ignores_the_solar_target_and_an_unknown_forecast():
    for solar in ((0.0, 14.0), (0.0, None), (None, None)):
        p = plan(until_full=True, solar=solar)
        assert charges(p, DAY) == [], solar
        assert max(level for _, level in p.soc_forecast) == 100.0, solar
    assert charges(plan(until_full=True, solar_charging=False), DAY) == []


@pytest.mark.parametrize("kw", [{"horizon": Horizon.CALENDAR_DAY}, {"load_w": None}])
def test_until_full_per_calendar_day_or_without_learned_use_starts_today(kw):
    assert len(charges(plan(until_full=True, **kw), DAY)) == 9


def test_until_full_still_uses_a_cheaper_evening():
    p = plan(until_full=True, today=[0.36] * 87 + [0.15] * 9, tomorrow=[0.18] * 24 + [0.36] * 72)
    assert len(charges(p, DAY)) == 9


def test_until_full_finishes_the_running_quarter():
    start = datetime.combine(DAY, EVENING, AMS).astimezone(UTC)
    p = plan(until_full=True, at=time(21, 50), charging_slot=start)
    assert [s.start for s in charges(p, DAY)] == [start]
