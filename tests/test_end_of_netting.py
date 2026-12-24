"""End of net metering on 1 January 2027 (issue #32): no sale at an estimated price."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import PlanInput, build_plan
from custom_components.victron_smart_ess.engine.savings import Interval, Ledger, empty_result
from custom_components.victron_smart_ess.engine.settings import Strategy, TariffSettings
from custom_components.victron_smart_ess.engine.tariff import apply_tariff
from custom_components.victron_smart_ess.providers import zonneplan

from .helpers import limits, settings

AMS = ZoneInfo("Europe/Amsterdam")
MIDNIGHT = datetime(2026, 12, 31, 23, tzinfo=UTC)  # 1 January 2027 00:00 in Amsterdam


def item(start: datetime, buy: float, **extra: float | None) -> dict:
    return {
        "start_date": start.isoformat(),
        "end_date": (start + timedelta(minutes=15)).isoformat(),
        "price_tax_included": {"amount": round(buy * 10_000_000)},
        **extra,
    }


def slots_for(items: list[dict]):
    result = zonneplan.parse(None, {"forecast": items})
    assert not result.errors
    return apply_tariff(result.prices, TariffSettings(), AMS), result.warnings


def plan_for(peak: dict, at: datetime = MIDNIGHT):
    """12 quarters; one cheap charge quarter at 00:15 and the given quarter at 01:00."""
    items = []
    for i in range(12):
        extra = peak if i == 4 else {"return_price": 0.06, "epex_price": 0.06}
        items.append(item(at + timedelta(minutes=15 * i), 0.05 if i == 1 else 0.28, **extra))
    slots, warnings = slots_for(items)
    plan = build_plan(
        PlanInput(
            prices=slots,
            settings=settings(
                strategy=Strategy.MAX_TRADING,
                charge_quarters=1,
                sell_quarters=1,
                round_trip_efficiency=1.0,
                battery_wear_cost=0.0,
                min_margin=0.08,
                auto_sell=True,
            ),
            limits=limits(battery_capacity_kwh=32),
            now=at,
            tz=AMS,
            soc=90,
        )
    )
    return plan, slots[4], warnings


def test_sell_price_switches_at_local_midnight():
    prices = {"return_price": 0.12, "epex_price": 0.12}
    slots, _ = slots_for(
        [item(MIDNIGHT - timedelta(minutes=15), 0.30, **prices), item(MIDNIGHT, 0.30, **prices)]
    )
    assert [(s.buy, s.sell, s.sell_basis) for s in slots] == [
        (0.30, 0.30, "netting"),
        (0.30, 0.12, "provider_return"),
    ]


@pytest.mark.parametrize(
    ("peak", "sell", "sold"),
    [
        ({"return_price": 0.12, "epex_price": 0.12}, 0.12, False),
        ({"return_price": 0.20, "epex_price": 0.12}, 0.20, True),  # a real price still sells
        ({"epex_price": 0.12}, None, False),  # was a sale at an estimated 0.1452
        ({"epex_price": 0.50}, None, False),
        ({"return_price": 0.14, "epex_price": 0.12}, None, False),  # terms of 2026
        ({}, None, False),
        ({"return_price": 0}, 0.0, False),
    ],
)
def test_only_a_real_feed_in_price_can_start_a_sale(peak, sell, sold):
    plan, slot, _ = plan_for(peak)
    assert slot.sell == sell
    assert plan.slots[4].sell == sell
    assert any(s.action is Action.SELL for s in plan.slots) is sold
    assert ("sell_price_unavailable" in plan.notes) is (sell is None)


@pytest.mark.parametrize("factor", [1.0, 1.1])  # night, and daylight with the bonus
def test_old_zonneplan_one_prices_are_dropped_from_2027(factor):
    old = {"return_price": (0.12 + 0.02) * factor, "epex_price": 0.12}
    before = item(MIDNIGHT - timedelta(minutes=15), 0.30, **old)
    noon = MIDNIGHT + timedelta(hours=12)
    result = zonneplan.parse(None, {"forecast": [before, item(noon, 0.30, **old)]})
    assert [p.return_price for p in result.prices] == [pytest.approx(0.14 * factor), None]
    assert result.warnings == ["zonneplan_return_outdated"]


def test_every_old_price_of_the_fixture_is_dropped_from_2027():
    """The fixture's ``return_price`` follows from ``price_tax_excluded``."""
    path = Path(__file__).parent / "fixtures" / "zonneplan_quarter_hourly.json"
    forecast = json.loads(path.read_text(encoding="utf-8"))["attributes"]["forecast"]
    assert all(
        p.return_price is not None for p in zonneplan.parse(None, {"forecast": forecast}).prices
    )
    for entry in forecast:
        for key in ("start_date", "end_date"):
            entry[key] = (datetime.fromisoformat(entry[key]) + timedelta(days=30)).isoformat()
    result = zonneplan.parse(None, {"forecast": forecast})
    assert len(result.prices) == 192
    assert all(p.return_price is None for p in result.prices)


@pytest.mark.parametrize("value", [0.12, (0.12 + 0.02 / 1.21) * 1.1])  # night, daylight
def test_new_zonneplan_one_prices_are_used(value):
    new = {"return_price": value, "return_price_base": 0.12, "epex_price": 0.12}
    slots, warnings = slots_for([item(MIDNIGHT + timedelta(hours=12), 0.30, **new)])
    assert slots[0].sell == pytest.approx(value, abs=1e-6) and warnings == []


@pytest.mark.parametrize(("sell", "result"), [(0.30, 0.07), (0.12, -0.11)])
def test_savings_of_one_exported_kwh(sell, result):
    """Stored at 0.20, wear 0.03: +0.07 while netting applies, -0.11 afterwards."""
    ledger, day = Ledger(), empty_result()
    for grid, buy, price, selling in ((1000, 0.20, 0.10, False), (-1000, 0.30, sell, True)):
        for _ in range(12):  # one hour in steps of 5 minutes
            ledger.add(day, Interval(300, grid, grid, buy, price, selling), efficiency=1, wear=0.03)
    assert day["trading_eur"] - day["wear_eur"] == pytest.approx(result)
