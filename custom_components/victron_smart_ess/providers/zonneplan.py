"""Native Zonneplan ONE support.

Reads the ``forecast`` attribute of the Zonneplan ONE integration's tariff sensors, e.g.
``Current quarter hourly electricity tariff``. Verified against the integration source
(fsaris/home-assistant-zonneplan-one, 2026.12):

* ``price_tax_included.amount`` / ``price_tax_excluded.amount`` are integers scaled by
  10,000,000 (the integration uses ``value_factor=0.0000001``).
* ``price_tax_included`` is the all-in consumer price (incl. energy tax and VAT).
* ``price_tax_excluded`` excludes energy tax but still includes VAT and Zonneplan's markup;
  it is NOT the feed-in compensation.
* Newer versions add ``epex_price`` and ``return_price`` (already EUR/kWh) per quarter.
  It is an estimate by that integration, not a price from the Zonneplan API.
* From 2027 the purchase surcharge is only paid back in daylight, as part of the
  "zonnebonus". Zonneplan ONE 2026.12.1 and newer follow this. Older versions keep adding
  EUR 0.02 to every quarter; those values are dropped for 2027 (``_outdated_return``).
* The legacy hourly ``forecast`` uses ``datetime`` + ``electricity_price`` (scaled).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from ..engine.models import RawPrice
from .base import ProviderResult, dig, parse_datetime, to_float

SCALE = 10_000_000
SOURCE = "zonneplan"

# 1 January 2027 00:00 in the Netherlands: start of the new feed-in terms.
TERMS_2027 = datetime(2026, 12, 31, 23, tzinfo=UTC)
OLD_MARKUP = 0.02  # EUR/kWh that Zonneplan ONE before 2026.12.1 adds to the market price
OLD_BONUS = 1.1
VAT = 1.21


def _scaled(value: Any) -> float | None:
    number = to_float(value)
    return None if number is None else number / SCALE


def _outdated_return(
    item: Mapping[str, Any],
    start: datetime,
    market: float | None,
    excl: float | None,
    value: float | None,
) -> bool:
    """True for a 2027 feed-in price that was calculated with the terms of 2026.

    The old formula starts from ``price_tax_excluded``; ``epex_price`` covers items
    without that field.
    """
    if start < TERMS_2027 or value is None or "return_price_base" in item:
        return False
    markets = [market, None if excl is None else (excl - OLD_MARKUP) / VAT]
    return any(
        abs(value - (m + OLD_MARKUP) * factor) < 1e-5
        for m in markets
        if m is not None
        for factor in (1.0, OLD_BONUS)
    )


def parse(
    state: str | None, attributes: Mapping[str, Any], options: Mapping[str, Any] | None = None
) -> ProviderResult:
    result = ProviderResult()
    result.current_value = to_float(state)
    forecast = attributes.get("forecast")
    if not isinstance(forecast, list) or not forecast:
        result.errors.append("zonneplan_forecast_missing")
        return result

    for item in forecast:
        if not isinstance(item, Mapping):
            result.warnings.append("invalid_item")
            continue
        if "price_tax_included" in item or "start_date" in item:
            start = parse_datetime(item.get("start_date"))
            end = parse_datetime(item.get("end_date"))
            incl = _scaled(dig(item, "price_tax_included.amount"))
            excl = _scaled(dig(item, "price_tax_excluded.amount"))
        else:  # legacy hourly structure
            start = parse_datetime(item.get("datetime") or item.get("start_date"))
            end = None
            incl = _scaled(item.get("electricity_price"))
            excl = _scaled(item.get("electricity_price_excl_tax"))
        if start is None or incl is None:
            result.warnings.append("invalid_item")
            continue
        if end is None:
            end = start + timedelta(hours=1)
        market = to_float(item.get("epex_price"))
        return_price = to_float(item.get("return_price"))
        if _outdated_return(item, start, market, excl, return_price):
            return_price = None
            if "zonneplan_return_outdated" not in result.warnings:
                result.warnings.append("zonneplan_return_outdated")
        result.prices.append(
            RawPrice(
                start=start,
                end=end,
                consumer_price=incl,
                consumer_price_excl_tax=excl,
                market_price=market,
                return_price=return_price,
                source=SOURCE,
            )
        )

    if not result.prices:
        result.errors.append("zonneplan_no_valid_prices")
    result.prices.sort(key=lambda p: p.start)
    return result
