"""Charge until full: BMS signal, decision and planner."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pytest

from custom_components.victron_smart_ess.engine.decision import DecisionInput, decide
from custom_components.victron_smart_ess.engine.full_charge import (
    HOLD,
    TAPER_QUARTERS,
    FullChargeStatus,
    evaluate_full_charge,
    remember_taper,
    taper_quarters,
)
from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan, slot_key
from custom_components.victron_smart_ess.engine.settings import ControlMode, Settings, Strategy
from custom_components.victron_smart_ess.safety.checks import SafetyIssue, SafetyResult, Severity

from .helpers import AMS, day_slots, limits, settings

DAY = date(2026, 12, 9)
TOMORROW = date(2026, 12, 10)
NOW = datetime.combine(DAY, time(0, 5), AMS)
S = FullChargeStatus


def judge(ccl, soc=100.0, *, enabled=True, charging=True, zero_for=None):
    return evaluate_full_charge(
        enabled=enabled,
        soc=soc,
        current_limits=ccl,
        charging=charging,
        zero_since=None if zero_for is None else NOW - zero_for,
        now=NOW,
    )


# --------------------------------------------------------------- BMS signal
@pytest.mark.parametrize(
    ("ccl", "soc", "zero_for", "expected"),
    [
        ([50.0], 100.0, None, S.ACTIVE),  # reads 100 % but still accepts charge
        ([0.0], 100.0, None, S.ACTIVE),  # first 0 A reading
        ([0.0], 100.0, HOLD - timedelta(seconds=1), S.ACTIVE),
        ([0.0], 100.0, HOLD, S.FULL),
        ([0.0], 95.0, HOLD, S.FULL),
        ([0.0], 94.9, HOLD, S.BMS_BLOCKED),  # cold cells or a fault
        ([0.0, 10.0], 100.0, HOLD, S.ACTIVE),  # second battery not full yet
        ([0.0, 0.0], 100.0, HOLD, S.FULL),
        ([], 100.0, None, S.NO_SENSOR),
        ([None], 100.0, HOLD, S.UNAVAILABLE),
        ([0.0, None], 100.0, HOLD, S.UNAVAILABLE),  # unknown is never 0 A
        ([0.0], None, HOLD, S.UNAVAILABLE),
    ],
)
def test_status(ccl, soc, zero_for, expected):
    assert judge(ccl, soc, zero_for=zero_for).status is expected


def test_switch_off_is_off():
    assert judge([0.0], enabled=False, zero_for=HOLD).status is S.OFF


def test_short_dip_restarts_the_hold_time():
    assert judge([5.0], zero_for=HOLD).zero_since is None
    assert judge([0.0]).zero_since == NOW


def test_resting_battery_at_zero_amps_does_not_end_the_switch():
    state = judge([0.0], charging=False)
    assert state.status is S.ACTIVE and state.zero_since is None


# ----------------------------------------------------------------- decision
def run(status, *, soc=100.0, action="charge", last=Action.IDLE, safety=None, force_min=60, **kw):
    s = settings(charge_until_full=status is not S.OFF, **kw)
    now = datetime.combine(DAY, time(12, 5), AMS)
    key = slot_key(datetime.combine(DAY, time(12, 0), AMS))
    overrides = {key: action} if action else {}
    plan = build_plan(
        PlanInput(day_slots(DAY, [0.25] * 96), s, limits(), now, AMS, overrides=overrides)
    )
    return decide(
        DecisionInput(
            plan=plan,
            settings=s,
            limits=limits(),
            safety=safety or SafetyResult([]),
            now=now,
            soc=soc,
            current_buy=0.25,
            last_action=last,
            force_until=now + timedelta(minutes=force_min),
            full_charge=status,
        )
    )


@pytest.mark.parametrize("soc", [92.0, 97.0, 100.0])
def test_planned_quarter_continues_above_the_normal_limit(soc):
    d = run(S.ACTIVE, soc=soc)
    assert d.action is Action.CHARGE and d.setpoint_w == 8000


def test_switch_does_not_charge_outside_planned_quarters():
    assert run(S.ACTIVE, soc=50.0, action=None).action is Action.IDLE


def test_stops_when_full_and_next_charge_uses_the_normal_limit():
    d = run(S.FULL, last=Action.CHARGE)
    assert d.action is Action.IDLE and d.reason == "battery_full" and d.setpoint_w == -30
    assert run(S.OFF, soc=95.0, last=Action.CHARGE).reason == "max_soc_reached"


def test_bms_blocking_is_not_reported_as_full():
    d = run(S.BMS_BLOCKED, soc=40.0, last=Action.CHARGE)
    assert d.action is Action.IDLE and d.reason == "bms_charge_blocked"


@pytest.mark.parametrize("status", [S.UNAVAILABLE, S.NO_SENSOR, S.OFF])
def test_without_a_usable_limit_the_normal_soc_limit_applies(status):
    assert run(status, soc=95.0, last=Action.CHARGE).reason == "max_soc_reached"


def test_unknown_soc_never_charges():
    assert run(S.ACTIVE, soc=None).reason == "soc_unknown"


def test_forced_charge_follows_the_switch():
    force = {"control_mode": ControlMode.FORCE_CHARGE, "action": None}
    assert run(S.ACTIVE, **force).action is Action.CHARGE
    full = run(S.FULL, **force)
    assert full.action is Action.IDLE and full.end_force
    blocked = run(S.BMS_BLOCKED, soc=40.0, **force)
    assert blocked.action is Action.IDLE and not blocked.end_force
    off = run(S.OFF, soc=96.0, **force)
    assert off.reason == "max_soc_reached" and off.end_force
    expired = run(S.ACTIVE, force_min=-1, **force)
    assert expired.reason == "force_expired" and expired.end_force


def test_safety_block_has_priority():
    blocked = SafetyResult([SafetyIssue("soc_stale", Severity.BLOCK_ALL)])
    assert run(S.ACTIVE, safety=blocked).reason == "safety_block"
    dess = SafetyResult([SafetyIssue("dess_active", Severity.BLOCK_ALL)])
    assert run(S.ACTIVE, safety=dess).setpoint_w is None


# ------------------------------------------------------------------ planner
def cheap_night(cheap: float = 0.28) -> list[float]:
    return [cheap] * 24 + [0.36] * 72


def plan_for(
    prices, *, full=True, soc=20.0, solar=None, tomorrow=None, overrides=None, taper=None, **kw
):
    kw.setdefault("strategy", Strategy.MAX_SELF_CONSUMPTION)
    # Own ranking off, so only the quarters added for the target count.
    kw.setdefault("charge_quarters", 0)
    slots = day_slots(DAY, prices)
    if tomorrow:
        slots += day_slots(TOMORROW, tomorrow)
    return build_plan(
        PlanInput(
            slots,
            settings(**kw),
            limits(),
            NOW,
            AMS,
            soc=soc,
            solar_kwh=solar or {},
            overrides=overrides or {},
            charge_until_full=full,
            taper_quarters=TAPER_QUARTERS if taper is None else taper,
        )
    )


def charges(plan, day=DAY):
    return [
        s for s in plan.slots if s.action is Action.CHARGE and s.start.astimezone(AMS).date() == day
    ]


def test_off_plans_nothing_extra():
    plan = plan_for(cheap_night(), full=False)
    assert charges(plan) == [] and plan.days[0].charge_target_reason is None


def test_plans_to_100_percent_plus_the_last_phase():
    plan = plan_for(cheap_night(), soc=80.0)
    # 32 kWh * 20 % = 6.4 kWh; 1.575 kWh per quarter -> 5, plus 4 for the last phase
    assert len(charges(plan)) == 5 + TAPER_QUARTERS
    assert all(s.buy == 0.28 for s in charges(plan))
    assert plan.days[0].charge_target_soc == 100.0
    assert plan.days[0].charge_target_reason == "until_full"
    assert max(level for _, level in plan.soc_forecast) == 100.0


def test_last_phase_is_planned_at_a_reported_100_percent():
    assert len(charges(plan_for(cheap_night(), soc=100.0))) == TAPER_QUARTERS


def test_price_rule_still_applies():
    plan = plan_for([0.30] * 96)
    assert charges(plan) == [] and plan.days[0].charge_target_reason is None


def test_tomorrow_only_when_today_is_not_enough():
    enough = plan_for(cheap_night(), soc=80.0, tomorrow=cheap_night())
    assert charges(enough) and charges(enough, TOMORROW) == []
    moved = plan_for([0.36] * 96, soc=80.0, tomorrow=cheap_night())
    assert charges(moved) == [] and charges(moved, TOMORROW)
    assert moved.days[1].charge_target_reason == "until_full"


def test_manual_sell_quarters_do_not_count_as_charging():
    kw = {"soc": 80.0, "tomorrow": cheap_night()}
    night = {slot_key(s.start): "sell" for s in day_slots(DAY, cheap_night()) if s.buy == 0.28}
    first = dict.fromkeys(
        (slot_key(s.start) for s in charges(plan_for(cheap_night(), **kw))), "sell"
    )
    # other cheap quarters today take over
    assert len(charges(plan_for(cheap_night(), overrides=first, **kw))) == 5 + TAPER_QUARTERS
    # the whole cheap night sells: tomorrow is needed
    plan = plan_for(cheap_night(), overrides=night, **kw)
    assert charges(plan) == [] and charges(plan, TOMORROW)


def test_lower_solar_target_is_ignored_once():
    solar = {DAY: 14.0, TOMORROW: 14.0}
    prices = cheap_night()
    normal = plan_for(prices, full=False, solar=solar, solar_charging=True)
    assert charges(normal)[0].charge_limit_soc == 70.0
    plan = plan_for(prices, solar=solar, solar_charging=True, tomorrow=prices)
    assert all(s.charge_limit_soc is None for s in charges(plan))
    assert plan.days[0].charge_target_reason == "until_full"
    # the battery is full by then: tomorrow leaves room for the sun again
    assert plan.days[1].charge_target_reason == "sun_expected"


def test_auto_charge_off_adds_nothing():
    assert charges(plan_for(cheap_night(), auto_charge=False)) == []


def test_stored_settings_without_the_key_keep_it_off():
    old = Settings().to_dict()
    old.pop("charge_until_full")
    assert Settings.from_dict(old).charge_until_full is False


# ------------------------------------------------------------- last phase
@pytest.mark.parametrize(
    ("minutes", "quarters"),
    [
        ([], TAPER_QUARTERS),
        ([42.0], 3),
        ([10.0], 1),
        ([0.0], 1),
        ([300.0], 8),
        ([20.0, 25.0, 100.0], 2),  # median: one slow charge does not move the plan
        ([200.0] * 5 + [30.0, 30.0, 30.0], 2),  # only the latest 5 count
    ],
)
def test_taper_quarters_from_measurements(minutes, quarters):
    assert taper_quarters(minutes) == quarters


def test_remember_taper_keeps_the_latest():
    kept: list[float] = []
    for minutes in range(1, 8):
        kept = remember_taper(kept, minutes + 0.04)
    assert kept == [3.0, 4.0, 5.0, 6.0, 7.0]


def test_planner_uses_the_learned_last_phase():
    assert len(charges(plan_for(cheap_night(), soc=100.0, taper=2))) == 2
    assert len(charges(plan_for(cheap_night(), soc=100.0, taper=6))) == 6
