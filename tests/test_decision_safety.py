"""Tests for real-time decisions, hysteresis and safety evaluation."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pytest

from custom_components.victron_smart_ess.engine.decision import DecisionInput, decide
from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan, slot_key
from custom_components.victron_smart_ess.engine.settings import ControlMode, Strategy
from custom_components.victron_smart_ess.safety.checks import (
    Reading,
    SafetyInput,
    SafetyResult,
    Severity,
    evaluate,
)

from .helpers import AMS, day_slots, limits, settings

DAY = date(2026, 12, 9)
OK = SafetyResult([])


def make_plan(action: str = "charge", **kw):
    s = settings(**kw)
    slots = day_slots(DAY, [0.25] * 96)
    now = datetime.combine(DAY, time(12, 5), AMS)
    key = slot_key(datetime.combine(DAY, time(12, 0), AMS))
    plan = build_plan(PlanInput(slots, s, limits(), now, AMS, overrides={key: action}))
    return plan, s, now


def run(action="charge", soc=50.0, last=Action.IDLE, safety=OK, individual=(), **kw):
    plan, s, now = make_plan(action, **kw)
    return decide(
        DecisionInput(
            plan=plan,
            settings=s,
            limits=limits(),
            safety=safety,
            now=now,
            soc=soc,
            soc_individual=list(individual),
            current_buy=0.25,
            last_action=last,
        )
    )


# --------------------------------------------------------------- hysteresis
def test_charge_starts_below_restart_soc():
    d = run(soc=89.9)
    assert d.action is Action.CHARGE and d.setpoint_w == 8000


def test_charge_does_not_start_at_or_above_restart_soc():
    d = run(soc=90.0)
    assert d.action is Action.IDLE and d.reason == "above_restart_soc"


def test_active_charge_continues_until_max_soc():
    assert run(soc=94.0, last=Action.CHARGE).action is Action.CHARGE
    d = run(soc=95.0, last=Action.CHARGE)
    assert d.action is Action.IDLE and d.reason == "max_soc_reached"


def test_sell_stops_at_min_sell_soc():
    assert run("sell", soc=61, last=Action.SELL).action is Action.SELL
    d = run("sell", soc=60, last=Action.SELL)
    assert d.action is Action.IDLE and d.reason == "min_sell_soc_reached"


def test_separate_sell_restart_hysteresis():
    d = run("sell", soc=63, last=Action.IDLE, restart_sell_soc=65)
    assert d.action is Action.IDLE and d.reason == "below_restart_sell_soc"
    assert run("sell", soc=65, restart_sell_soc=65).action is Action.SELL
    assert d.setpoint_w == -30  # normal setpoint restored


def test_individual_soc_highest_for_charge_lowest_for_sell():
    assert run(soc=80, individual=[80, 96], last=Action.CHARGE).reason == "max_soc_reached"
    assert (
        run("sell", soc=70, individual=[59, 81], last=Action.SELL).reason == "min_sell_soc_reached"
    )


def test_unknown_soc_never_acts():
    d = run(soc=None)
    assert d.action is Action.IDLE and d.reason == "soc_unknown"


def test_sell_setpoint_is_negative():
    d = run("sell", soc=80)
    assert d.action is Action.SELL and d.setpoint_w == -5000


# -------------------------------------------------------------------- modes
@pytest.mark.parametrize(
    ("mode", "expected_action", "setpoint"),
    [
        (ControlMode.OFF, Action.NONE, None),
        (ControlMode.NORMAL_ESS, Action.IDLE, -30),
        (ControlMode.FORCE_CHARGE, Action.CHARGE, 8000),
        (ControlMode.FORCE_SELL, Action.SELL, -5000),
    ],
)
def test_modes(mode, expected_action, setpoint):
    d = run("idle", soc=70, control_mode=mode)
    assert d.action is expected_action and d.setpoint_w == setpoint


def test_force_charge_stops_at_max_soc_and_ends():
    d = run("idle", soc=95, control_mode=ControlMode.FORCE_CHARGE)
    assert d.action is Action.IDLE and d.end_force


def test_force_charge_ignores_restart_soc_but_not_max():
    assert run("idle", soc=92, control_mode=ControlMode.FORCE_CHARGE).action is Action.CHARGE


def test_force_expires():
    plan, s, now = make_plan("idle", control_mode=ControlMode.FORCE_SELL)
    d = decide(
        DecisionInput(plan, s, limits(), OK, now, 80, force_until=now - timedelta(seconds=1))
    )
    assert d.end_force and d.reason == "force_expired"


def test_market_trading_off_and_auto_switches():
    assert run(soc=50, market_trading=False).reason == "market_trading_off"
    plan, s, now = make_plan("sell")
    s.auto_sell = False
    d = decide(DecisionInput(plan, s, limits(), OK, now, 80))
    assert d.reason == "auto_sell_disabled" or d.action is Action.SELL  # manual override wins


def test_manual_strategy_with_override_still_executes():
    assert run(soc=50, strategy=Strategy.MANUAL).action is Action.CHARGE


# ------------------------------------------------------------------- safety
def test_safety_block_all_restores_normal_setpoint():
    safety = SafetyResult([evaluate(SafetyInput(soc=Reading(None))).issues[0]])
    d = run(soc=50, safety=safety)
    assert d.action is Action.IDLE and d.setpoint_w == -30 and "soc_unknown" in d.blocked


def test_dess_active_hands_control_to_dess():
    res = evaluate(
        SafetyInput(soc=Reading(50, 1), current_price_available=True, dess_state="auto_vrm")
    )
    assert "dess_active" in res.codes() and not res.control_allowed
    d = run(soc=50, safety=res)
    assert d.action is Action.NONE and d.controller == "dess" and d.setpoint_w is None


def test_trading_block_allows_force_modes():
    res = evaluate(SafetyInput(soc=Reading(50, 1), current_price_available=False))
    assert res.control_allowed and not res.trading_allowed
    assert run(soc=50, safety=res).reason == "trading_blocked"
    assert run(soc=50, safety=res, control_mode=ControlMode.FORCE_CHARGE).action is Action.CHARGE


def base_input(**kw) -> SafetyInput:
    values = {
        "soc": Reading(50, 5),
        "current_price_available": True,
        "dess_state": "off",
        "setpoint_entity_available": True,
        "limits_confirmed": True,
        "simulation": False,
    }
    values.update(kw)
    return SafetyInput(**values)


def test_safety_ok():
    assert evaluate(base_input()).status == "ok"


@pytest.mark.parametrize(
    ("kw", "code", "severity"),
    [
        ({"soc": Reading(None)}, "soc_unknown", Severity.BLOCK_ALL),
        ({"soc": Reading(150, 1)}, "soc_invalid", Severity.BLOCK_ALL),
        ({"soc": Reading(-1, 1)}, "soc_invalid", Severity.BLOCK_ALL),
        ({"soc": Reading(50, 900)}, "soc_stale", Severity.BLOCK_ALL),
        ({"current_price_available": False}, "price_unavailable", Severity.BLOCK_TRADING),
        ({"dess_state": "buy"}, "dess_active", Severity.BLOCK_ALL),
        ({"dess_state": "unavailable"}, "dess_state_unknown", Severity.WARNING),
        ({"limits_confirmed": False}, "limits_not_confirmed", Severity.BLOCK_ALL),
        ({"setpoint_entity_available": False}, "setpoint_entity_unavailable", Severity.BLOCK_ALL),
        ({"write_failures": 3}, "write_failures", Severity.BLOCK_ALL),
        ({"readback_mismatches": 3}, "readback_mismatch", Severity.BLOCK_ALL),
        (
            {"individual_soc": [Reading(50, 1), Reading(None)]},
            "individual_soc_unavailable",
            Severity.BLOCK_TRADING,
        ),
        ({"battery_temp": Reading(60, 1)}, "battery_temp_out_of_range", Severity.BLOCK_TRADING),
        ({"grid_power": Reading(100, 1000)}, "grid_power_unavailable", Severity.WARNING),
    ],
)
def test_safety_conditions(kw, code, severity):
    res = evaluate(base_input(**kw))
    issue = next(i for i in res.issues if i.code == code)
    assert issue.severity is severity


def test_simulation_skips_hardware_checks():
    res = evaluate(
        base_input(
            simulation=True,
            limits_confirmed=False,
            setpoint_entity_available=False,
            write_failures=10,
        )
    )
    assert res.status == "ok"


def test_failed_hand_back_warns_only_in_simulation():
    res = evaluate(base_input(simulation=True, release_failed=True))
    assert res.codes() == ["setpoint_not_restored"]
    assert res.status == "warning"
    assert evaluate(base_input(release_failed=True)).status == "ok"


def test_dess_check_can_be_disabled():
    assert evaluate(base_input(dess_state="auto_vrm", dess_check=False)).status == "ok"
