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
  ``return_price = (price_tax_excluded - 0.02) / 1.21 + 0.02`` with a 10 % "zonnebonus"
  while the sun is up and the price is positive.
* The legacy hourly ``forecast`` uses ``datetime`` + ``electricity_price`` (scaled).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from ..engine.models import RawPrice
from .base import ProviderResult, dig, parse_datetime, to_float

SCALE = 10_000_000
SOURCE = "zonneplan"


def _scaled(value: Any) -> float | None:
    number = to_float(value)
    return None if number is None else number / SCALE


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
        result.prices.append(
            RawPrice(
                start=start,
                end=end,
                consumer_price=incl,
                consumer_price_excl_tax=excl,
                market_price=to_float(item.get("epex_price")),
                return_price=to_float(item.get("return_price")),
                source=SOURCE,
            )
        )

    if not result.prices:
        result.errors.append("zonneplan_no_valid_prices")
    result.prices.sort(key=lambda p: p.start)
    return result
