"""Tests for price providers and the tariff model."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from custom_components.victron_smart_ess.engine.models import RawPrice
from custom_components.victron_smart_ess.engine.settings import (
    BuyModel,
    SellModel,
    TariffSettings,
)
from custom_components.victron_smart_ess.engine.tariff import apply_tariff, buy_price, sell_price
from custom_components.victron_smart_ess.providers import (
    merge_sell_prices,
    parse_prices,
)
from custom_components.victron_smart_ess.providers.base import parse_datetime, unit_factor

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 9, 12, 7, tzinfo=UTC)


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


# ------------------------------------------------------------------ Zonneplan
def test_zonneplan_scale_and_structure():
    fx = load("zonneplan_quarter_hourly.json")
    result = parse_prices("zonneplan", fx["state"], fx["attributes"], {}, NOW)
    assert result.ok
    assert len(result.prices) == 192
    first = result.prices[0]
    raw = fx["attributes"]["forecast"][0]
    assert first.consumer_price == pytest.approx(raw["price_tax_included"]["amount"] / 10_000_000)
    assert first.consumer_price_excl_tax == pytest.approx(
        raw["price_tax_excluded"]["amount"] / 10_000_000
    )
    assert first.return_price == raw["return_price"]
    assert first.market_price == raw["epex_price"]
    assert 0.0 < first.consumer_price < 1.0  # sanity: EUR/kWh range
    assert (first.end - first.start) == timedelta(minutes=15)


def test_zonneplan_return_price_differs_from_tax_excluded():
    fx = load("zonneplan_quarter_hourly.json")
    result = parse_prices("zonneplan", fx["state"], fx["attributes"], {}, NOW)
    for price in result.prices[:10]:
        assert price.return_price != pytest.approx(price.consumer_price_excl_tax)


def test_zonneplan_legacy_items_without_return_price():
    fx = load("zonneplan_legacy_items.json")
    result = parse_prices("zonneplan", fx["state"], fx["attributes"], {}, NOW)
    assert result.ok and len(result.prices) == 8
    assert all(p.return_price is None for p in result.prices)


def test_zonneplan_hourly_legacy_format():
    attrs = {
        "forecast": [
            {
                "datetime": "2026-12-09T11:00:00+00:00",
                "electricity_price": 2500000,
                "electricity_price_excl_tax": 1500000,
            },
            {
                "datetime": "2026-12-09T12:00:00+00:00",
                "electricity_price": -500000,
                "electricity_price_excl_tax": -900000,
            },
        ]
    }
    result = parse_prices("zonneplan", "0.25", attrs, {}, NOW)
    assert [p.consumer_price for p in result.prices] == [0.25, -0.05]
    assert result.prices[0].end - result.prices[0].start == timedelta(hours=1)


@pytest.mark.parametrize(
    "attrs",
    [{}, {"forecast": None}, {"forecast": "x"}, {"forecast": []}, {"forecast": [{"foo": 1}]}],
)
def test_zonneplan_invalid_structures(attrs):
    result = parse_prices("zonneplan", "unknown", attrs, {}, NOW)
    assert not result.ok
    assert result.errors


def test_zonneplan_negative_and_zero_prices():
    attrs = {
        "forecast": [
            {
                "start_date": "2026-12-09T12:00:00+00:00",
                "end_date": "2026-12-09T12:15:00+00:00",
                "price_tax_included": {"amount": 0},
                "price_tax_excluded": {"amount": -1200000},
            },
            {
                "start_date": "2026-12-09T12:15:00+00:00",
                "end_date": "2026-12-09T12:30:00+00:00",
                "price_tax_included": {"amount": -800000},
                "price_tax_excluded": {"amount": -2000000},
            },
        ]
    }
    result = parse_prices("zonneplan", "0", attrs, {}, NOW)
    assert [p.consumer_price for p in result.prices] == [0.0, -0.08]
    assert result.prices[1].consumer_price_excl_tax == -0.2


# ------------------------------------------------------------------- EPEX
def test_epex_eur_and_ct_formats():
    fx = load("epex_spot.json")
    result = parse_prices("epex_spot", fx["state"], fx["attributes"], {}, NOW)
    assert result.ok and len(result.prices) == 96
    assert result.prices[0].market_price == fx["attributes"]["data"][0]["price_per_kwh"]
    attrs = {
        "data": [
            {
                "start_time": "2026-12-09T12:00:00+00:00",
                "end_time": "2026-12-09T13:00:00+00:00",
                "price_ct_per_kwh": 12.5,
            }
        ]
    }
    result = parse_prices("epex_spot", "12.5", attrs, {}, NOW)
    assert result.prices[0].market_price == 0.125
    result = parse_prices("epex_spot", "12.5", attrs, {"price_kind": "consumer"}, NOW)
    assert result.prices[0].consumer_price == 0.125 and result.prices[0].market_price is None


def test_epex_missing_data():
    result = parse_prices("epex_spot", "unavailable", {}, {}, NOW)
    assert not result.ok and "epex_data_missing" in result.errors


# ---------------------------------------------------------------- generic
def test_generic_state_only_gives_current_quarter():
    result = parse_prices("generic", "23.4", {"unit_of_measurement": "ct/kWh"}, {}, NOW)
    assert len(result.prices) == 1
    price = result.prices[0]
    assert price.consumer_price == pytest.approx(0.234)
    assert price.start == datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
    assert price.source == "current_state"


def test_generic_unknown_state_is_not_zero():
    result = parse_prices("generic", "unknown", {"unit_of_measurement": "EUR/kWh"}, {}, NOW)
    assert not result.prices
    assert "price_unavailable" in result.errors


def test_generic_unknown_unit():
    result = parse_prices("generic", "0.2", {"unit_of_measurement": "kWh"}, {}, NOW)
    assert "unknown_unit" in result.errors


def test_generic_nordpool_style_forecast():
    attrs = {
        "unit_of_measurement": "EUR/MWh",
        "raw_today": [
            {
                "start": "2026-12-09T00:00:00+01:00",
                "end": "2026-12-09T01:00:00+01:00",
                "value": 120.0,
            },
            {
                "start": "2026-12-09T01:00:00+01:00",
                "end": "2026-12-09T02:00:00+01:00",
                "value": -10.0,
            },
        ],
    }
    result = parse_prices(
        "generic", "120", attrs, {"forecast_attribute": "raw_today", "price_kind": "market"}, NOW
    )
    forecast = [p for p in result.prices if p.source == "generic"]
    assert [p.market_price for p in forecast] == [0.12, -0.01]
    # "now" is not covered by the forecast: the current state fills only the current quarter
    assert [p.source for p in result.prices].count("current_state") == 1


def test_unknown_provider():
    assert parse_prices("nope", "1", {}, {}, NOW).errors == ["unknown_provider:nope"]


def test_unit_factor_and_datetime_parsing():
    assert unit_factor("€/kWh") == 1.0
    assert unit_factor("ct/kWh") == 0.01
    assert unit_factor("EUR/MWh") == 0.001
    assert unit_factor(None) is None
    assert parse_datetime("2026-12-09T12:00:00Z") == datetime(2026, 12, 9, 12, tzinfo=UTC)
    assert parse_datetime("2026-12-09T12:00:00").tzinfo is UTC
    assert parse_datetime("garbage") is None
    assert parse_datetime(1765281600) == datetime(2025, 12, 9, 12, tzinfo=UTC)


def test_merge_separate_sell_entity():
    start = datetime(2026, 12, 9, 12, tzinfo=UTC)
    buy = [
        RawPrice(
            start + timedelta(minutes=15 * i),
            start + timedelta(minutes=15 * (i + 1)),
            consumer_price=0.3,
        )
        for i in range(4)
    ]
    sell = [RawPrice(start, start + timedelta(hours=1), market_price=0.1)]
    merged = merge_sell_prices(buy, sell)
    assert all(p.return_price == 0.1 for p in merged)


# ----------------------------------------------------------------- tariff
def _raw(start: datetime) -> RawPrice:
    return RawPrice(
        start,
        start + timedelta(minutes=15),
        consumer_price=0.30,
        consumer_price_excl_tax=0.15,
        market_price=0.10,
        return_price=0.11,
    )


def test_owner_strategy_netting_until_2026_then_excl_tax():
    tariff = TariffSettings(
        sell_model=SellModel.CONSUMER_EXCL_TAX, netting_enabled=True, netting_end="2027-01-01"
    )
    dec = _raw(datetime(2026, 12, 31, 22, tzinfo=UTC))
    jan = _raw(datetime(2027, 1, 1, 12, tzinfo=UTC))
    assert buy_price(dec, tariff)[0] == 0.30
    assert sell_price(dec, tariff) == (0.30, "netting")
    assert sell_price(jan, tariff) == (0.15, "consumer_excl_tax")


def test_provider_return_is_never_replaced_by_an_estimate():
    tariff = TariffSettings(netting_enabled=False, sell_model=SellModel.PROVIDER_RETURN)
    raw = _raw(datetime(2027, 2, 1, tzinfo=UTC))
    assert sell_price(raw, tariff)[0] == 0.11
    no_return = RawPrice(raw.start, raw.end, consumer_price=0.3, market_price=0.10)
    assert sell_price(no_return, tariff) == (None, "missing_return")
    zero = RawPrice(raw.start, raw.end, consumer_price=0.3, return_price=0.0)
    assert sell_price(zero, tariff) == (0.0, "provider_return")
    # Choosing the formula or the market price yourself keeps working.
    tariff.sell_model = SellModel.FORMULA
    assert sell_price(no_return, tariff)[0] == pytest.approx(0.121)
    tariff.sell_model = SellModel.MARKET
    assert sell_price(no_return, tariff)[0] == 0.10


def test_formula_buy_and_sell_with_bonus_and_fee():
    tariff = TariffSettings(
        buy_model=BuyModel.FORMULA,
        sell_model=SellModel.FORMULA,
        netting_enabled=False,
        buy_markup=0.02,
        energy_tax=0.10,
        sell_markup=0.01,
        sell_bonus_factor=1.1,
        sell_fee=0.005,
    )
    raw = _raw(datetime(2027, 2, 1, tzinfo=UTC))
    assert buy_price(raw, tariff)[0] == pytest.approx((0.10 + 0.02 + 0.10) * 1.21)
    assert sell_price(raw, tariff)[0] == pytest.approx((0.11 * 1.21) * 1.1 - 0.005)
    negative = RawPrice(raw.start, raw.end, market_price=-0.10)
    assert sell_price(negative, tariff)[0] == pytest.approx(
        (-0.09 * 1.21) - 0.005
    )  # no bonus on negative


def test_missing_prices_stay_missing():
    tariff = TariffSettings(netting_enabled=False)
    raw = RawPrice(datetime(2027, 2, 1, tzinfo=UTC), datetime(2027, 2, 1, 0, 15, tzinfo=UTC))
    slots = apply_tariff([raw], tariff)
    assert slots[0].buy is None and slots[0].sell is None


def test_invalid_netting_end_disables_netting():
    tariff = TariffSettings(netting_end="not-a-date", sell_model=SellModel.MARKET)
    raw = _raw(datetime(2026, 6, 1, tzinfo=UTC))
    assert sell_price(raw, tariff) == (0.10, "market")


def test_netting_ends_at_local_midnight():
    """1 January 00:00 in Amsterdam is 31 December 23:00 UTC."""
    tz = ZoneInfo("Europe/Amsterdam")
    tariff = TariffSettings(sell_model=SellModel.CONSUMER_EXCL_TAX)
    raw = [
        _raw(datetime(2026, 12, 31, 22, 45, tzinfo=UTC)),
        _raw(datetime(2026, 12, 31, 23, 0, tzinfo=UTC)),
    ]
    assert [s.sell_basis for s in apply_tariff(raw, tariff, tz)] == ["netting", "consumer_excl_tax"]
