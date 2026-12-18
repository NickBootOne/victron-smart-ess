"""Planned versus actual per quarter (issue #23)."""

from __future__ import annotations

from datetime import datetime, timedelta

from custom_components.victron_smart_ess.engine.review import (
    MAX_CAUSES,
    Observation,
    QuarterRecord,
    QuarterReview,
    summarise,
)
from custom_components.victron_smart_ess.storage.review import ReviewTracker

from .helpers import AMS

Q0 = datetime(2026, 12, 9, 18, 0, tzinfo=AMS)
Q = timedelta(minutes=15)


def seen(action="sell", reason="planned_sell", blocked=(), battery_w=-4000.0, soc=60.0, **kw):
    return Observation(
        action=action,
        reason=reason,
        blocked=tuple(blocked),
        battery_w=battery_w,
        soc=soc,
        seconds=kw.get("seconds", 30.0),
        simulation=kw.get("simulation", False),
        at=kw.get("at"),
    )


def test_quarter_as_planned():
    review = QuarterReview()
    assert review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen(soc=60)) is None
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen(soc=58))
    done = review.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, 0.3, 0.3), seen("idle", soc=57))
    assert done is not None and done.as_planned
    assert (done.actual_action, done.soc_start, done.soc_end, done.causes) == ("sell", 60, 58, [])
    assert done.battery_w == -4000


def test_plan_is_frozen_at_the_start_of_the_quarter():
    review = QuarterReview()
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen())
    review.observe(Q0, Q0 + Q, ("idle", 0, 0.4, 0.4), seen())  # re-planned meanwhile
    done = review.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, None, None), seen("idle"))
    assert done is not None and done.planned_action == "sell"


def test_different_from_the_plan_keeps_the_reasons():
    review = QuarterReview()
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen())
    for _ in range(3):
        review.observe(
            Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen("idle", "trading_blocked", ["soc_stale"])
        )
    done = review.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, None, None), seen("idle"))
    assert done is not None and done.as_planned is False
    assert done.actual_action == "idle"  # most of the quarter
    assert done.causes == ["trading_blocked", "soc_stale"]


def test_simulation_is_never_as_planned():
    review = QuarterReview()
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen(simulation=True))
    done = review.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, None, None), seen("idle"))
    assert done is not None and done.as_planned is False and done.causes == ["simulation"]


def test_causes_are_bounded_and_long_gaps_count_little():
    review = QuarterReview()
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen(seconds=0))
    for n in range(10):
        review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen("idle", f"r{n}", seconds=3600))
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen("sell", seconds=30))
    done = review.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, None, None), seen("idle"))
    assert done is not None and len(done.causes) == MAX_CAUSES and done.actual_action == "idle"


def test_none_counts_as_idle_and_unknown_readings_are_kept_unknown():
    review = QuarterReview()
    review.observe(
        Q0, Q0 + Q, ("idle", 0, 0.3, 0.3), seen("none", "mode_off", battery_w=None, soc=None)
    )
    done = review.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, None, None), seen("idle"))
    assert done is not None and done.actual_action == "idle"
    assert done.battery_w is None and done.soc_start is None and done.as_planned


def test_record_round_trip_and_summary():
    record = QuarterRecord(
        Q0.isoformat(),
        (Q0 + Q).isoformat(),
        0.4,
        0.4,
        "sell",
        -4000,
        "idle",
        12.0,
        60,
        59,
        causes=["min_sell_soc_reached"],
    )
    assert QuarterRecord.from_dict(record.as_dict()) == record
    ok = QuarterRecord(Q0.isoformat(), Q0.isoformat(), None, None, "idle", 0, "idle")
    assert summarise([record, ok, record]) == {
        "quarters": 3,
        "as_planned": 1,
        "causes": [("min_sell_soc_reached", 2)],
    }


def test_tracker_keeps_yesterday_and_today_only():
    tracker = ReviewTracker(None, "entry")
    now = datetime(2026, 12, 7, 0, 0, tzinfo=AMS)
    for _ in range(3 * 96 * 2 + 1):  # three days and one update after midnight
        start = now.replace(minute=now.minute // 15 * 15, second=0)
        tracker.observe(
            now,
            (start, start + Q),
            ("idle", 0, 0.3, 0.3),
            {
                "action": "idle",
                "reason": "planned",
                "blocked": (),
                "battery_w": 0.0,
                "soc": 50.0,
                "simulation": False,
            },
            AMS,
        )
        now += timedelta(minutes=7, seconds=30)
    report = tracker.report(now, AMS)
    assert len(report["yesterday"]["records"]) == 96
    assert report["yesterday"]["summary"] == {"quarters": 96, "as_planned": 96, "causes": []}
    assert len(report["today"]["records"]) == 1  # the running quarter
    assert report["today"]["summary"]["quarters"] == 0
    assert len(tracker.records) <= 2 * 96


def test_tracker_skips_quarters_without_a_plan():
    tracker = ReviewTracker(None, "entry")
    tracker.observe(Q0, None, ("idle", None, None, None), {}, AMS)
    assert tracker.report(Q0, AMS)["today"]["records"] == []


def test_running_quarter_survives_a_restart():
    review = QuarterReview()
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen(soc=60))
    review.observe(Q0, Q0 + Q, ("sell", -4000, 0.4, 0.4), seen("idle", "trading_blocked"))
    restored = QuarterReview.from_dict(review.to_dict())
    # back within the same quarter: the plan, the start SoC and the reasons are kept
    for _ in range(2):
        restored.observe(Q0, Q0 + Q, ("idle", 0, 0.4, 0.4), seen("idle", "trading_blocked"))
    done = restored.observe(Q0 + Q, Q0 + 2 * Q, ("idle", 0, None, None), seen("idle"))
    assert done is not None and done.planned_action == "sell" and done.soc_start == 60
    assert done.causes == ["trading_blocked"]
    assert QuarterReview.from_dict(None).record is None
    assert QuarterReview.from_dict({"record": "x"}).record is None


def test_quarter_is_finished_when_no_plan_follows():
    tracker = ReviewTracker(None, "entry")
    data = {
        "action": "idle",
        "reason": "planned",
        "blocked": (),
        "battery_w": 0.0,
        "soc": 50.0,
        "simulation": False,
    }
    tracker.observe(Q0, (Q0, Q0 + Q), ("idle", 0, 0.3, 0.3), data, AMS)
    tracker.observe(Q0 + Q + timedelta(minutes=1), None, ("idle", None, None, None), data, AMS)
    report = tracker.report(Q0 + Q + timedelta(minutes=1), AMS)
    assert report["today"]["summary"]["quarters"] == 1
    assert len(report["today"]["records"]) == 1  # finished, nothing running


def test_time_belongs_to_the_action_that_was_applied():
    review = QuarterReview()
    plan = ("charge", 12000, 0.1, 0.1)
    timeline = [(0, "charge"), (300, "idle"), (310, "charge"), (600, "idle"), (610, "charge")]
    last = 0
    for t, action in [*timeline, (890, "charge")]:
        review.observe(
            Q0,
            Q0 + Q,
            plan,
            seen(action, battery_w=4000.0, seconds=t - last, at=Q0 + timedelta(seconds=t)),
        )
        last = t
    done = review.observe(
        Q0 + Q,
        Q0 + 2 * Q,
        ("idle", 0, None, None),
        seen("idle", seconds=10, at=Q0 + Q + timedelta(seconds=0)),
    )
    assert done is not None and done.actual_action == "charge" and done.as_planned


def test_an_interval_is_split_at_the_quarter_boundary():
    review = QuarterReview()
    review.observe(Q0, Q0 + Q, ("idle", 0, 0.3, 0.3), seen("idle", at=Q0))
    # sell starts 14:00 in: 60 s of selling before the boundary, 240 s after it
    review.observe(
        Q0, Q0 + Q, ("idle", 0, 0.3, 0.3), seen("sell", seconds=840, at=Q0 + timedelta(seconds=840))
    )
    done = review.observe(
        Q0 + Q,
        Q0 + 2 * Q,
        ("idle", 0, 0.3, 0.3),
        seen("idle", seconds=300, at=Q0 + Q + timedelta(seconds=240)),
    )
    assert done is not None and done.actual_action == "idle"
    nxt = review.running()
    assert nxt is not None and nxt.actual_action == "sell"  # 240 s of selling so far


def test_tracker_credits_the_last_interval_to_the_ending_quarter():
    tracker = ReviewTracker(None, "entry")

    def at(sec, action):
        now = Q0 + timedelta(seconds=sec)
        start = Q0 if sec < 900 else Q0 + Q
        data = {
            "action": action,
            "reason": "planned",
            "blocked": (),
            "battery_w": 0.0,
            "soc": 50.0,
            "simulation": False,
        }
        tracker.observe(now, (start, start + Q), ("idle", 0, 0.3, 0.3), data, AMS)

    for sec, action in [
        (0, "idle"),
        (300, "idle"),
        (420, "charge"),
        (700, "charge"),
        (900, "idle"),
    ]:
        at(sec, action)
    first = tracker.records[Q0.isoformat()]
    assert first.actual_action == "charge"  # 480 of 900 seconds
    running = tracker.report(Q0 + Q, AMS)["today"]["records"][-1]
    assert running["actual_action"] == "idle"


def test_running_quarter_keeps_recording_when_the_plan_disappears():
    tracker = ReviewTracker(None, "entry")

    def data(action, reason="planned"):
        return {
            "action": action,
            "reason": reason,
            "blocked": (),
            "battery_w": 0.0,
            "soc": 50.0,
            "simulation": False,
        }

    tracker.observe(Q0, (Q0, Q0 + Q), ("charge", 12000, 0.1, 0.1), data("charge"), AMS)
    for minute in range(1, 14):
        now = Q0 + timedelta(minutes=minute)
        tracker.observe(now, None, ("idle", None, None, None), data("idle", "no_plan_for_now"), AMS)
    tracker.observe(
        Q0 + timedelta(minutes=14), (Q0, Q0 + Q), ("idle", 0, 0.1, 0.1), data("charge"), AMS
    )
    tracker.observe(Q0 + Q, (Q0 + Q, Q0 + 2 * Q), ("idle", 0, 0.1, 0.1), data("idle"), AMS)
    first = tracker.records[Q0.isoformat()]
    assert first.planned_action == "charge" and first.actual_action == "idle"
    assert first.causes == ["no_plan_for_now"]


def test_no_stale_action_after_quarters_without_prices():
    tracker = ReviewTracker(None, "entry")

    def data(action):
        return {
            "action": action,
            "reason": "planned",
            "blocked": (),
            "battery_w": 0.0,
            "soc": 50.0,
            "simulation": False,
        }

    plan = ("sell", -8000, 0.3, 0.3)
    for minute in (0, 5, 10):
        tracker.observe(Q0 + timedelta(minutes=minute), (Q0, Q0 + Q), plan, data("sell"), AMS)
    for minute in (15, 20, 25):  # next quarter: no prices, idle
        tracker.observe(Q0 + timedelta(minutes=minute), None, plan, data("idle"), AMS)
    q2 = Q0 + 2 * Q
    tracker.observe(q2, (q2, q2 + Q), ("idle", 0, 0.3, 0.3), data("idle"), AMS)
    tracker.observe(
        q2 + timedelta(minutes=1), (q2, q2 + Q), ("idle", 0, 0.3, 0.3), data("idle"), AMS
    )
    assert tracker.records[Q0.isoformat()].actual_action == "sell"
    running = tracker.report(q2 + timedelta(minutes=1), AMS)["today"]["records"][-1]
    assert running["start"] == q2.isoformat() and running["actual_action"] == "idle"
    assert running["planned_action"] == "idle"
