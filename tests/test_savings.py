"""Savings compared with the same house without a battery (issue #3): worked examples."""

from __future__ import annotations

import pytest

from custom_components.victron_smart_ess.engine.savings import (
    DAY_S,
    Interval,
    Ledger,
    day_summary,
    empty_result,
    totals,
)


def hour(ledger, day, *, grid, battery, buy, sell, selling=False, efficiency=1.0, wear=0.0):
    for _ in range(12):  # one hour in steps of 5 minutes
        ledger.add(
            day,
            Interval(300, grid, battery, buy, sell, selling),
            efficiency=efficiency,
            wear=wear,
        )


def test_cheap_night_charge_used_by_the_house_in_the_evening():
    """4 kWh bought at 0.10, 2 kWh used at 0.40: saves 2 x (0.40 - 0.10) = 0.60."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=4000, battery=4000, buy=0.10, sell=0.05)
    assert day["self_use_eur"] == 0  # charging is not a result yet
    hour(ledger, day, grid=0, battery=-2000, buy=0.40, sell=0.30)
    assert day["self_use_eur"] == pytest.approx(0.60)
    assert ledger.stored_kwh == pytest.approx(2.0) and ledger.stored_eur == pytest.approx(0.20)


def test_netting_solar_stored_and_used_saves_nothing():
    """While netting applies, storing solar for the evening at the same price earns 0."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=0, battery=4000, buy=0.25, sell=0.25)  # solar into the battery
    hour(ledger, day, grid=0, battery=-4000, buy=0.25, sell=0.25)
    assert day["self_use_eur"] == pytest.approx(0.0)


def test_netting_trading_earns_the_spread():
    """Solar stored at 0.25 (export given up) and sold at 0.40: 4 x 0.15 = 0.60 trading."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=0, battery=4000, buy=0.25, sell=0.25)
    hour(ledger, day, grid=-4000, battery=-4000, buy=0.40, sell=0.40, selling=True)
    assert day["trading_eur"] == pytest.approx(0.60) and day["self_use_eur"] == 0


def test_without_netting_solar_is_worth_the_low_feed_in_price():
    """Solar stored instead of exported at 0.02, used instead of buying at 0.35."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=-1000, battery=3000, buy=0.20, sell=0.02)  # 4 kW sun, 3 kW stored
    hour(ledger, day, grid=0, battery=-3000, buy=0.35, sell=0.05)
    assert day["self_use_eur"] == pytest.approx(3 * (0.35 - 0.02))


def test_conversion_losses_are_included():
    """81 % round trip: 4 kWh AC in, 3.6 kWh stored, 3.24 kWh AC out."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=4000, battery=3600, buy=0.10, sell=0.05, efficiency=0.81)
    hour(ledger, day, grid=0, battery=-3600, buy=0.40, sell=0.30, efficiency=0.81)
    assert day["self_use_eur"] == pytest.approx(3.24 * 0.40 - 4 * 0.10)


def test_result_lands_on_the_day_the_energy_is_used():
    ledger, monday, tuesday = Ledger(), empty_result(), empty_result()
    hour(ledger, monday, grid=4000, battery=4000, buy=0.10, sell=0.05)
    hour(ledger, tuesday, grid=0, battery=-4000, buy=0.30, sell=0.20)
    assert monday["self_use_eur"] == 0 and monday["trading_eur"] == 0
    assert tuesday["self_use_eur"] == pytest.approx(0.80)
    assert Ledger.from_dict(ledger.to_dict()) == ledger


def test_energy_of_unknown_cost_is_not_counted():
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=0, battery=-2000, buy=0.40, sell=0.30)
    assert day["self_use_eur"] == 0 and day["discharged_kwh"] == pytest.approx(2.0)


def test_wear_is_kept_apart():
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=4000, battery=4000, buy=0.10, sell=0.05, wear=0.05)
    hour(ledger, day, grid=0, battery=-2000, buy=0.40, sell=0.30, wear=0.05)
    summary = day_summary(day, seconds=2 * 3600)
    assert summary is not None
    assert summary["wear_eur"] == pytest.approx(0.10)
    assert summary["net_eur"] == pytest.approx(0.60 - 0.10)
    assert summary["complete"] is True


@pytest.mark.parametrize(
    "step",
    [
        Interval(300, None, 1000, 0.1, 0.1, False),
        Interval(300, 1000, None, 0.1, 0.1, False),
        Interval(300, 1000, 1000, None, 0.1, False),
        Interval(3600, 1000, 1000, 0.1, 0.1, False),  # Home Assistant was not running
    ],
)
def test_missing_data_makes_the_day_incomplete_never_zero(step):
    ledger, day = Ledger(), empty_result()
    ledger.add(day, step, efficiency=1.0, wear=0.0)
    assert day["tracked_s"] == 0 and ledger.stored_kwh == 0
    summary = day_summary(day)
    assert summary is not None and summary["complete"] is False


def test_days_without_savings_data_stay_unknown():
    assert day_summary(None) is None
    assert totals({})["complete"] is False


def test_totals_add_up_and_carry_incomplete_days():
    full = {"trading_eur": 0.5, "self_use_eur": 1.0, "wear_eur": 0.1, "net_eur": 1.4}
    month = {
        "2026-12-01": {**full, "complete": True},
        "2026-12-02": {**full, "complete": False},
    }
    out = totals(month)
    assert out == {
        "trading_eur": 1.0,
        "self_use_eur": 2.0,
        "wear_eur": 0.2,
        "net_eur": 2.8,
        "days": 2,
        "complete": False,
    }
    assert day_summary(empty_result(), seconds=DAY_S)["complete"] is False  # type: ignore[index]


def test_corrupt_ledger_starts_empty():
    assert Ledger.from_dict({"stored_kwh": "x"}) == Ledger()
    assert Ledger.from_dict(None) == Ledger()


def test_history_books_savings_per_day():
    from custom_components.victron_smart_ess.storage.history import HistoryTracker, Sample

    tracker = HistoryTracker(None, "entry")
    t = 1_800_000_000.0

    def sample(day, grid, battery, buy, action="idle"):
        nonlocal t
        tracker.add(
            Sample(
                day=day,
                timestamp=t,
                grid_import_total_kwh=None,
                grid_export_total_kwh=None,
                battery_power_w=battery,
                buy=buy,
                sell=buy,
                action=action,
                active=True,
                grid_power_w=grid,
            )
        )
        t += 300

    for _ in range(12):
        sample("2026-12-08", 4000, 4000, 0.10, "charge")
    for _ in range(12):
        sample("2026-12-09", 0, -2000, 0.40)
    savings = tracker.summary()["savings"]
    assert savings["2026-12-08"]["net_eur"] == 0
    assert savings["2026-12-09"]["self_use_eur"] == pytest.approx(0.60, abs=0.06)
    assert savings["2026-12-09"]["complete"] is False  # only one hour tracked


def test_energy_used_while_prices_are_missing_leaves_the_ledger():
    """4 kWh at 0.10 used without prices, then 4 kWh at 0.30 used at 0.40: saves 0.40."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=4000, battery=4000, buy=0.10, sell=0.05)
    hour(ledger, day, grid=0, battery=-4000, buy=None, sell=None)
    hour(ledger, day, grid=4000, battery=4000, buy=0.30, sell=0.05)
    hour(ledger, day, grid=0, battery=-4000, buy=0.40, sell=0.30)
    assert day["self_use_eur"] == pytest.approx(0.40)


def test_energy_charged_without_a_price_is_not_counted():
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=4000, battery=4000, buy=0.10, sell=0.05)
    hour(ledger, day, grid=4000, battery=4000, buy=None, sell=None)
    hour(ledger, day, grid=0, battery=-8000, buy=0.40, sell=0.30)
    assert day["self_use_eur"] == pytest.approx(4 * (0.40 - 0.10))


def test_unknown_battery_movement_starts_the_cost_basis_over():
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=4000, battery=4000, buy=0.10, sell=0.05)
    ledger.add(day, Interval(3600, 0, 0, 0.1, 0.1, False), efficiency=1.0, wear=0.0)  # downtime
    assert ledger == Ledger()


def test_history_restart_after_a_long_downtime_resets_the_basis():
    from custom_components.victron_smart_ess.storage.history import HistoryTracker, Sample

    tracker = HistoryTracker(None, "entry")
    tracker.ledger = Ledger(4.0, 0.4)
    tracker._last_ts = 1_800_000_000.0
    tracker.add(
        Sample("2026-12-09", 1_800_000_000.0 + 3600, None, None, 0.0, 0.3, 0.3, "idle", True, 0.0)
    )
    assert tracker.ledger == Ledger()
    tracker2 = HistoryTracker(None, "entry")
    tracker2.ledger = Ledger(4.0, 0.4)
    tracker2._last_ts = 1_800_000_000.0
    tracker2.add(
        Sample("2026-12-09", 1_800_000_000.0 + 60, None, None, 0.0, 0.3, 0.3, "idle", True, 0.0)
    )
    assert tracker2.ledger == Ledger(4.0, 0.4)


def test_energy_already_in_the_battery_keeps_its_share_unknown():
    """4 kWh of unknown cost, 4 kWh charged at 0.10, 4 kWh used at 0.40: half is known."""
    ledger, day = Ledger(), empty_result()
    ledger.seed(4.0)
    hour(ledger, day, grid=4000, battery=4000, buy=0.10, sell=0.05)
    hour(ledger, day, grid=0, battery=-4000, buy=0.40, sell=0.30)
    assert day["self_use_eur"] == pytest.approx(0.60)


def test_seed_only_once_after_a_start_or_reset():
    ledger = Ledger()
    ledger.seed(None)
    assert not ledger.seeded
    ledger.seed(3.0)
    ledger.seed(5.0)
    assert ledger.unknown_kwh == pytest.approx(3.0)
    ledger.invalidate()
    ledger.seed(2.0)
    assert ledger.unknown_kwh == pytest.approx(2.0)
    assert Ledger.from_dict(ledger.to_dict()) == ledger


def test_cost_with_and_without_the_battery():
    """4 kWh bought at 0.10 on top of 1 kWh for the house, 2 kWh used at 0.40 later."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=5000, battery=4000, buy=0.10, sell=0.05)
    charged = day_summary(day)
    assert charged["cost_with_eur"] == pytest.approx(0.50)
    assert charged["cost_without_eur"] == pytest.approx(0.10)  # charging alone costs money
    assert charged["net_eur"] == 0
    hour(ledger, day, grid=0, battery=-2000, buy=0.40, sell=0.05)
    out = day_summary(day, seconds=7200)
    assert (out["cost_with_eur"], out["cost_without_eur"]) == (
        pytest.approx(0.50),
        pytest.approx(0.90),
    )
    assert out["cost_complete"] is True


def test_cost_difference_equals_the_saving_when_all_charged_energy_is_used():
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=5000, battery=4000, buy=0.10, sell=0.05, efficiency=0.81)
    hour(ledger, day, grid=-1000, battery=-4000, buy=0.40, sell=0.20, efficiency=0.81)
    out = day_summary(day)
    assert out["cost_without_eur"] - out["cost_with_eur"] == pytest.approx(out["net_eur"], abs=1e-3)


def test_cost_of_solar_export_without_the_battery():
    """2 kWh of solar goes into the battery instead of to the grid at 0.05."""
    ledger, day = Ledger(), empty_result()
    hour(ledger, day, grid=0, battery=2000, buy=0.30, sell=0.05)
    out = day_summary(day)
    assert out["cost_with_eur"] == 0 and out["cost_without_eur"] == pytest.approx(-0.10)


def test_cost_is_unknown_for_days_recorded_before_it_existed():
    old = {"trading_eur": 1.0, "self_use_eur": 1.0, "wear_eur": 0.0, "tracked_s": DAY_S}
    out = day_summary({**empty_result(), **old})
    assert out["complete"] is True and out["net_eur"] == 2.0
    assert out["cost_with_eur"] is None and out["cost_without_eur"] is None
    assert out["cost_complete"] is False
