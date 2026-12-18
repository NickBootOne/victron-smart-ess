"""Expected full / empty time (issue #24)."""

from __future__ import annotations

from datetime import datetime, time, timedelta

from custom_components.victron_smart_ess.engine.consumption import Expected
from custom_components.victron_smart_ess.engine.eta import soc_eta
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan
from custom_components.victron_smart_ess.engine.settings import Strategy

from .helpers import AMS, day_slots, limits, settings

T0 = datetime(2026, 12, 9, 12, 0, tzinfo=AMS)
Q = timedelta(minutes=15)


def points(*levels):
    return [(T0 + i * Q, v) for i, v in enumerate(levels)]


def test_full():
    assert soc_eta(points(50, 70, 89.8, 90), full_soc=90, empty_soc=10) == {
        "kind": "full",
        "at": (T0 + 2 * Q).isoformat(),
        "soc": 90,
    }


def test_empty():
    eta = soc_eta(points(30, 20, 10), full_soc=90, empty_soc=10)
    assert eta is not None and eta["kind"] == "empty" and eta["at"] == (T0 + 2 * Q).isoformat()


def test_neither():
    assert soc_eta(points(50, 50, 55, 45), full_soc=90, empty_soc=10) is None


def test_unknown_soc():
    assert soc_eta(None, full_soc=90, empty_soc=10) is None
    assert soc_eta([], full_soc=90, empty_soc=10) is None


def test_already_full_shows_when_empty():
    eta = soc_eta(points(90, 90, 60, 10), full_soc=90, empty_soc=10)
    assert eta is not None and eta["kind"] == "empty"


def test_already_empty_shows_when_full():
    eta = soc_eta(points(10, 10, 50, 90), full_soc=90, empty_soc=10)
    assert eta is not None and eta["kind"] == "full"


DAY = datetime(2026, 12, 9).date()


def plan(soc, now_t, expected=None, **kw):
    kw.setdefault("strategy", Strategy.BALANCED)
    kw.setdefault("battery_floor_soc", 10.0)
    kw.setdefault("min_sell_soc", 20.0)
    prices = [0.10 if q < 24 else 0.30 for q in range(96)]
    return build_plan(
        PlanInput(
            prices=day_slots(DAY, prices),
            settings=settings(**kw),
            limits=limits(),
            now=datetime.combine(DAY, now_t, AMS),
            tz=AMS,
            soc=soc,
            expected_load=expected or {},
        )
    )


def test_plan_shows_when_night_charging_is_full():
    p = plan(30.0, time(0, 5))
    assert p.soc_eta is not None and p.soc_eta["kind"] == "full"
    assert p.soc_eta["soc"] == round(settings().max_charge_soc)


def test_plan_shows_when_the_house_empties_the_battery():
    load = {s.start: Expected(2000.0, 2000.0) for s in day_slots(DAY)}
    p = plan(40.0, time(18, 0), expected=load, sell_quarters=0)
    assert p.soc_eta is not None and p.soc_eta["kind"] == "empty" and p.soc_eta["soc"] == 10
    assert p.as_dict()["soc_eta"] == p.soc_eta


def test_plan_without_soc_has_no_time():
    assert plan(None, time(0, 5)).soc_eta is None
