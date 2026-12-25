"""Victron's own minimum SoC and BatteryLife (issue #43)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from custom_components.victron_smart_ess.engine.consumption import Expected
from custom_components.victron_smart_ess.engine.discharge_floor import (
    DischargeFloor,
    FloorStatus,
    evaluate_floor,
    with_floor,
)
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan
from custom_components.victron_smart_ess.victron.catalog import (
    ROLE_BY_KEY,
    Candidate,
    match_score,
)

from .helpers import AMS, day_slots, limits, settings

LOW = "soc_below_battery_life_dynamic_soc_limit"


@pytest.mark.parametrize(
    ("state", "status", "battery_life"),
    [
        (LOW, FloorStatus.BLOCKED, True),
        ("sustain", FloorStatus.BLOCKED, True),
        ("soc_below_soc_limit_24_hours", FloorStatus.SLOW_CHARGE, True),
        ("recharge", FloorStatus.RECHARGE, True),
        ("self_consumption", FloorStatus.OK, True),
        ("self_consumption_soc_below_min", FloorStatus.BLOCKED, False),
        ("recharge_no_battery_life", FloorStatus.RECHARGE, False),
        ("self_consumption_soc_above_min", FloorStatus.OK, False),
        ("unavailable", FloorStatus.UNKNOWN, False),
        ("something_new", FloorStatus.UNKNOWN, False),
        (None, FloorStatus.UNKNOWN, False),
    ],
)
def test_states(state: str | None, status: FloorStatus, battery_life: bool) -> None:
    floor = evaluate_floor(state, 45.0)
    assert (floor.status, floor.battery_life) == (status, battery_life)
    assert floor.blocked is (status not in (FloorStatus.OK, FloorStatus.UNKNOWN))


def test_floor_is_the_resume_level_while_blocked() -> None:
    assert evaluate_floor(LOW, 45.0).floor_soc == 48.0
    assert evaluate_floor("self_consumption", 45.0).floor_soc == 45.0
    assert evaluate_floor(None, 45.0).floor_soc == 45.0
    assert evaluate_floor(LOW, None).floor_soc is None
    assert evaluate_floor(LOW, 100.0).resume_soc == 100.0
    assert evaluate_floor(LOW, 400.0).limit_soc is None


def test_limits_are_only_raised() -> None:
    s = settings(battery_floor_soc=10, min_sell_soc=30, restart_sell_soc=35)
    assert with_floor(s, DischargeFloor()) is s
    assert with_floor(s, evaluate_floor(LOW, None)) is s
    assert with_floor(s, evaluate_floor("self_consumption", 5.0)) is s
    mid = with_floor(s, evaluate_floor("self_consumption", 20.0))
    assert (mid.battery_floor_soc, mid.min_sell_soc, mid.restart_sell_soc) == (20, 30, 35)
    high = with_floor(s, evaluate_floor(LOW, 45.0))
    assert (high.battery_floor_soc, high.min_sell_soc, high.restart_sell_soc) == (48, 48, 48)
    assert (s.battery_floor_soc, s.min_sell_soc) == (10, 30)  # the user's settings stay


def _forecast(soc: float, floor: DischargeFloor) -> list[float]:
    prices = day_slots(date(2026, 12, 9))
    s = settings(charge_quarters=0, absolute_charge_price=-1.0, battery_floor_soc=10)
    plan = build_plan(
        PlanInput(
            prices=prices,
            settings=with_floor(s, floor),
            limits=limits(),
            now=prices[0].start + timedelta(minutes=1),
            tz=AMS,
            soc=soc,
            expected_load={p.start: Expected(1000.0, 1000.0) for p in prices},
        )
    )
    assert plan.soc_forecast
    if floor.blocked:
        assert plan.soc_eta is None  # it does not get empty: nothing goes out
    return [level for _, level in plan.soc_forecast]


def test_forecast_stops_at_the_active_limit() -> None:
    assert min(_forecast(60.0, DischargeFloor())) < 20
    assert min(_forecast(60.0, evaluate_floor("self_consumption", 45.0))) == 45.0


def test_forecast_stays_flat_while_blocked() -> None:
    assert set(_forecast(46.0, evaluate_floor(LOW, 45.0))) == {46.0}
    assert set(_forecast(36.0, evaluate_floor(LOW, 45.0))) == {36.0}


def test_detection_tells_state_and_mode_apart() -> None:
    state = Candidate(
        "sensor.gx_ess_batterylife_state", "victron_gx", "system_ess_batterylife_state_sensor"
    )
    mode = Candidate("select.gx_ess_mode", "victron_gx", "system_ess_batterylife_state")
    limit = Candidate(
        "sensor.gx_active_soc_limit", "victron_gx", "system_control_active_soc_limit", unit="%"
    )
    assert match_score(ROLE_BY_KEY["battery_life_state"], state) > 0
    assert match_score(ROLE_BY_KEY["battery_life_state"], mode) == 0
    assert match_score(ROLE_BY_KEY["ess_mode"], state) == 0
    assert match_score(ROLE_BY_KEY["active_soc_limit"], limit) > 0
