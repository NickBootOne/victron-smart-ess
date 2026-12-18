"""Learned household consumption (issue #2): profile, storage budget, forecast and reserve."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.victron_smart_ess.engine.consumption import (
    MIN_SAMPLES,
    SLOTS,
    ConsumptionProfile,
    Expected,
    QuarterAccumulator,
    day_type,
    house_load_w,
    quarter_index,
)
from custom_components.victron_smart_ess.engine.models import Action, PlanSlot
from custom_components.victron_smart_ess.engine.planner import (
    PlanInput,
    _reserve_for_house,
    _soc_forecast,
    build_plan,
)
from custom_components.victron_smart_ess.engine.settings import Strategy
from custom_components.victron_smart_ess.storage.consumption import ConsumptionTracker

from .helpers import AMS, day_slots, limits, settings

UTC = ZoneInfo("UTC")
MONDAY = date(2026, 12, 7)
DAY = date(2026, 12, 9)


# ------------------------------------------------------------------ meters
def test_house_load_from_the_meters():
    # 500 W import + 2000 W solar, battery charging 1000 W DC (needs ~1054 W AC)
    assert house_load_w(500, 1000, 2000, 0, 0.9) == pytest.approx(500 + 2000 - 1000 / 0.9**0.5)
    # discharging 2000 W DC delivers ~1897 W AC; the EV charger is not household use
    assert house_load_w(3000, -2000, 0, 3000, 0.9) == pytest.approx(2000 * 0.9**0.5)
    assert house_load_w(-500, 0, 0, 0, 0.9) == 0.0  # never negative


@pytest.mark.parametrize("missing", ["grid", "battery", "pv", "ev"])
def test_house_load_needs_every_reading(missing):
    values = {"grid": 100.0, "battery": 0.0, "pv": 0.0, "ev": 0.0}
    values[missing] = None  # type: ignore[assignment]
    assert house_load_w(values["grid"], values["battery"], values["pv"], values["ev"], 0.9) is None


def test_quarter_index_and_day_type():
    assert quarter_index(datetime(2026, 12, 9, 0, 14)) == 0
    assert quarter_index(datetime(2026, 12, 9, 23, 45)) == SLOTS - 1
    assert day_type(MONDAY) == "weekday"
    assert day_type(MONDAY + timedelta(days=5)) == "weekend"


# ------------------------------------------------------------------ quarters
def test_accumulator_averages_a_quarter():
    acc = QuarterAccumulator()
    start = datetime(2026, 12, 9, 18, 0, tzinfo=AMS)
    assert acc.add(start, 1000, 0, 0) is None
    for _ in range(30):  # 30 x 30 s = full quarter: half at 1000 W, half at 3000 W (+500 W sun)
        acc.add(start, 1000, 0, 15)
        acc.add(start, 3000, 500, 15)
    done = acc.add(start + timedelta(minutes=15), 0, 0, 30)
    assert done == (start, pytest.approx(2000), pytest.approx(1750))


def test_accumulator_skips_a_mostly_missing_quarter():
    acc = QuarterAccumulator()
    start = datetime(2026, 12, 9, 18, 0, tzinfo=AMS)
    acc.add(start, 1000, 0, 300)  # 5 of 15 minutes
    acc.add(start, None, 0, 300)  # unknown reading: not counted
    assert acc.add(start + timedelta(minutes=15), 1000, 0, 30) is None


# ------------------------------------------------------------------ profile
def learn(profile: ConsumptionProfile, first: date, days: int, house=lambda q: 400.0, sun=0.0):
    for d in range(days):
        day = first + timedelta(days=d)
        for q in range(SLOTS):
            start = datetime.combine(day, time(q // 4, (q % 4) * 15), AMS)
            profile.add(start, house(q), house(q) - sun)


def test_profile_is_not_used_until_enough_days():
    profile = ConsumptionProfile()
    learn(profile, MONDAY, MIN_SAMPLES - 1)
    assert profile.expected(datetime.combine(DAY, time(18), AMS)) is None
    learn(profile, MONDAY + timedelta(days=2), 1)
    assert profile.expected(datetime.combine(DAY, time(18), AMS)) == Expected(400.0, 400.0)
    # weekdays and weekends are learned apart
    assert profile.expected(datetime.combine(MONDAY + timedelta(days=5), time(18), AMS)) is None


def test_profile_follows_recent_weeks():
    profile = ConsumptionProfile()
    learn(profile, MONDAY, 3, house=lambda q: 400.0)
    for week in (1, 2):  # two weeks later the house uses 1000 W (5 weekdays per week)
        learn(profile, MONDAY + timedelta(weeks=week), 5, house=lambda q: 1000.0)
    value = profile.expected(datetime.combine(MONDAY, time(18), AMS))
    # after two weeks about 90 % of the change has been picked up
    assert value is not None and 880 < value.house_w <= 1000


def test_gaps_take_the_nearest_trusted_slots():
    profile = ConsumptionProfile()
    # the battery charges every night 01:00-03:00: no measurement for those slots
    for d in range(4):
        day = MONDAY + timedelta(days=d)
        for q in range(SLOTS):
            if 4 <= q < 12:
                continue
            start = datetime.combine(day, time(q // 4, (q % 4) * 15), AMS)
            profile.add(start, 300.0 if q < 4 else 600.0, 0.0)
    value = profile.expected(datetime.combine(DAY, time(2), AMS))
    assert value is not None and value.house_w == pytest.approx(450.0)


def test_dst_days_do_not_break_the_profile():
    profile = ConsumptionProfile()
    for day in (date(2026, 3, 30), date(2026, 3, 31), date(2026, 4, 1)):
        start = datetime.combine(day, time(0), AMS).astimezone(UTC)
        end = datetime.combine(day + timedelta(days=1), time(0), AMS).astimezone(UTC)
        while start < end:
            profile.add(start.astimezone(AMS), 500.0, 500.0)
            start += timedelta(minutes=15)
    # the short day of 29 March is not needed: weekdays after it are learned fine
    assert profile.expected(datetime(2026, 4, 2, 2, 30, tzinfo=AMS)) is not None


def test_stored_size_stays_within_budget_after_years():
    profile = ConsumptionProfile()
    learn(profile, MONDAY, 3 * 365, house=lambda q: 1234.5678 + q)
    stored = json.dumps(profile.to_dict())
    assert len(stored) < 10_000  # issue budget: < 50 KB, whatever the number of days
    restored = ConsumptionProfile.from_dict(json.loads(stored))
    assert restored.expected(datetime.combine(DAY, time(18), AMS)) is not None


@pytest.mark.parametrize("bad", [None, "x", {"weekday": "x"}, {"weekday": [[1, 2, 3]] * 5}])
def test_malformed_store_starts_fresh(bad):
    profile = ConsumptionProfile.from_dict(bad)
    assert not profile.ready("weekday") and not profile.ready("weekend")


def test_tracker_learns_reset_and_summary():
    tracker = ConsumptionTracker(None, "entry")
    now = datetime.combine(MONDAY, time(0), AMS)
    for _ in range(4 * 96 * 30):  # 4 weekdays, an update every 30 s
        tracker.add(now, 800.0, 0.0)
        now += timedelta(seconds=30)
    summary = tracker.summary(now, AMS)
    assert summary["ready"] == {"weekday": True, "weekend": False}
    assert summary["days"]["weekday"] == pytest.approx(4.0, abs=0.1)
    assert summary["today_kwh"] == pytest.approx(800 * 24 / 1000, abs=0.1)
    tracker.reset()
    assert tracker.summary(now, AMS)["ready"]["weekday"] is False


def test_tracker_ignores_long_gaps():
    tracker = ConsumptionTracker(None, "entry")
    start = datetime.combine(MONDAY, time(0), AMS)
    tracker.add(start, 800.0, 0.0)
    tracker.add(start + timedelta(hours=2), 800.0, 0.0)  # Home Assistant was down
    assert tracker.profile.learned_quarters("weekday") == 0


# ------------------------------------------------------------------ planner
def load(net_w: float, house_w: float | None = None) -> dict:
    slots = day_slots(DAY)
    return {s.start: Expected(house_w if house_w is not None else net_w, net_w) for s in slots}


def evening_prices() -> list[float]:
    """Night 0.20, day 0.30, expensive 19:00-21:00 (0.45), cheaper late evening (0.25)."""
    return [0.20 if q < 24 else 0.30 if q < 76 else 0.45 if q < 84 else 0.25 for q in range(96)]


def plan(soc=40.0, now_t=time(18, 55), expected=None, bms_charge_w=None, **kw):
    kw.setdefault("strategy", Strategy.BALANCED)
    kw.setdefault("sell_quarters", 4)
    kw.setdefault("battery_wear_cost", 0.01)
    kw.setdefault("min_sell_soc", 30.0)
    kw.setdefault("restart_sell_soc", 35.0)
    kw.setdefault("battery_floor_soc", 25.0)
    return build_plan(
        PlanInput(
            prices=day_slots(DAY, evening_prices()),
            settings=settings(**kw),
            limits=limits(),
            now=datetime.combine(DAY, now_t, AMS),
            tz=AMS,
            soc=soc,
            expected_load=load(3000) if expected is None else expected,
            bms_charge_w=bms_charge_w,
        )
    )


def sells(p):
    return [s for s in p.slots if s.action is Action.SELL]


def reserved(p):
    return [s for s in p.slots if "reserve_for_house" in s.rejected]


def test_soc_forecast_drains_with_learned_use():
    flat = plan(expected={}, sell_quarters=0)
    drained = plan(sell_quarters=0)
    assert {v for _, v in flat.soc_forecast} == {40.0}
    levels = [v for _, v in drained.soc_forecast]
    # 3 kW: 0.75 kWh / sqrt(0.9) per quarter = 2.47 % of 32 kWh, down to the floor
    assert levels[1] - levels[2] == pytest.approx(2.47, abs=0.05)  # a full quarter
    assert min(levels) == 25.0 and levels == sorted(levels, reverse=True)


def test_solar_surplus_fills_the_battery_in_the_forecast():
    p = plan(expected=load(-2000), sell_quarters=0)
    levels = [v for _, v in p.soc_forecast]
    assert levels[-1] > levels[0] and max(levels) <= 100.0


def test_sell_is_kept_for_the_house_when_buying_back_costs_more():
    normal = plan(expected={})
    assert len(sells(normal)) == 4  # sells at 0.45 pay off against the 0.20 night
    p = plan()
    dropped = reserved(p)
    assert dropped, "the house runs low at 0.45: selling at 0.45 - wear does not pay"
    assert all(s.action is Action.IDLE and s.buy == 0.45 for s in dropped)
    assert len(sells(p)) + len(dropped) == 4


def test_sell_is_kept_when_the_battery_lasts():
    assert reserved(plan(soc=90.0)) == []


def test_reserve_only_in_the_balanced_strategy_and_when_on():
    assert reserved(plan(strategy=Strategy.MAX_TRADING)) == []
    assert reserved(plan(consumption_planning=False)) == []


def test_floor_never_above_the_minimum_sell_soc():
    p = plan(sell_quarters=0, battery_floor_soc=50.0, min_sell_soc=30.0)
    assert min(v for _, v in p.soc_forecast) == 30.0


def test_house_keeps_draining_when_selling_stops_at_the_minimum():
    # At the sell minimum normal ESS supplies the house, down to the house floor.
    p = plan(soc=30.0, battery_floor_soc=10.0, sell_quarters=8)
    levels = [v for _, v in p.soc_forecast]
    assert levels[1] < 30.0 and min(levels) == 10.0


def test_reserve_uses_the_bms_charge_cap():
    def run(bms_w):
        slots = [
            PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.20] * 4 + [0.45] * 92)
        ]
        for slot in slots[:4]:
            slot.action, slot.power_w = Action.CHARGE, 15000
        slots[4].action, slots[4].power_w = Action.SELL, -4000
        expected = {slot.start: Expected(2000.0, 2000.0) for slot in slots[:10]}
        _reserve_for_house(
            slots,
            10.0,
            settings=settings(min_sell_soc=10.0, battery_floor_soc=10.0),
            limits=limits(),
            now=slots[0].start,
            load=expected,
            bms_w=bms_w,
            until_full=False,
        )
        return slots[4]

    assert run(None).action is Action.SELL  # 4 strong charge quarters cover the house
    kept = run(1000)  # the BMS only takes 1 kW: the house runs short right after the sell
    assert kept.action is Action.IDLE and "reserve_for_house" in kept.rejected


def test_reserve_follows_the_plain_forecast_where_nothing_is_learned():
    # Only quarters after the charges have a learned value (e.g. weekend not learned yet).
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.45] * 96)]
    for slot in slots[:4]:
        slot.action, slot.power_w = Action.CHARGE, 15000
    slots[4].action, slots[4].power_w = Action.SELL, -4000
    expected = {slot.start: Expected(2000.0, 2000.0) for slot in slots[4:10]}
    _reserve_for_house(
        slots,
        10.0,
        settings=settings(min_sell_soc=10.0, battery_floor_soc=10.0),
        limits=limits(),
        now=slots[0].start,
        load=expected,
        bms_w=None,
        until_full=False,
    )
    assert slots[4].action is Action.SELL


def test_solar_refill_ends_the_need_for_earlier_sells():
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.45] * 96)]
    slots[0].action, slots[0].power_w = Action.SELL, -4000
    sun = {slot.start: Expected(500.0, -8000.0) for slot in slots[1:40]}  # refills to 100 %
    evening = {slot.start: Expected(3000.0, 3000.0) for slot in slots[40:96]}
    _reserve_for_house(
        slots,
        20.0,
        settings=settings(min_sell_soc=10.0, battery_floor_soc=10.0),
        limits=limits(),
        now=slots[0].start,
        load=sun | evening,
        bms_w=None,
        until_full=False,
    )
    assert slots[0].action is Action.SELL


def test_idle_quarters_use_the_normal_setpoint():
    # +3 kW normal setpoint covers a 3 kW net load: the battery stays where it is.
    p = plan(sell_quarters=0, normal_setpoint_w=3000)
    assert {v for _, v in p.soc_forecast} == {40.0}


def test_solar_keeps_filling_after_the_charge_limit():
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.20] * 96)]
    for slot in slots[:8]:
        slot.action, slot.power_w = Action.CHARGE, 15000
    sun = {slot.start: Expected(500.0, -8000.0) for slot in slots[:8]}
    points = _soc_forecast(
        slots,
        80.0,
        settings(max_charge_soc=80.0),
        limits(),
        slots[0].start,
        load=sun,
    )
    assert points is not None and points[8][1] == 100.0


def test_bms_cap_also_limits_solar_charging():
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.20] * 96)]
    sun = {slots[0].start: Expected(0.0, -8000.0)}
    points = _soc_forecast(
        slots[:1], 20.0, settings(), limits(), slots[0].start, load=sun, bms_w=1000
    )
    assert points is not None and points[1][1] == pytest.approx(20.7, abs=0.05)


def test_running_quarter_counts_only_its_remaining_part():
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.20] * 96)]
    load_ = {slots[0].start: Expected(4000.0, 4000.0)}
    one_minute_left = slots[0].end - timedelta(minutes=1)
    points = _soc_forecast(slots[:1], 22.0, settings(), limits(), one_minute_left, load=load_)
    # 4 kW for 1 minute: 0.067 kWh / sqrt(0.9) of 32 kWh = 0.2 %
    assert points is not None and points[1][1] == pytest.approx(21.8, abs=0.05)


def test_no_shortage_when_the_normal_setpoint_covers_the_house():
    p = plan(
        soc=35.0,
        normal_setpoint_w=3000,
        min_sell_soc=30.0,
        restart_sell_soc=32.0,
        battery_floor_soc=30.0,
    )
    assert reserved(p) == []
    assert sells(p)


def test_normal_setpoint_is_clamped_to_the_installation():
    # +10 kW normal setpoint, but the grid connection only imports 3 kW: 4 kW house drains.
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.30] * 96)]
    house = {slots[0].start: Expected(4000.0, 4000.0)}
    points = _soc_forecast(
        slots[:1],
        20.0,
        settings(normal_setpoint_w=10000),
        limits(max_grid_import_w=3000),
        slots[0].start,
        load=house,
    )
    assert points is not None and points[1][1] < 20.0


def test_a_quarter_that_just_reaches_the_floor_is_not_a_shortage():
    # 4 kW export + 2 kW house for one quarter from 14.94 % ends at 10 %; then a charge.
    slots = [PlanSlot(p.start, p.end, p.buy, 0.40) for p in day_slots(DAY, [0.45] * 96)]
    slots[0].action, slots[0].power_w = Action.SELL, -4000
    slots[1].action, slots[1].power_w = Action.CHARGE, 15000
    house = {slot.start: Expected(2000.0, 2000.0) for slot in slots[:2]}
    _reserve_for_house(
        slots,
        14.94,
        settings=settings(min_sell_soc=10.0, battery_floor_soc=10.0),
        limits=limits(),
        now=slots[0].start,
        load=house,
        bms_w=None,
        until_full=False,
    )
    assert slots[0].action is Action.SELL
