"""EPEX Spot support (mampfes/ha-epex-spot).

The EPEX Spot integration exposes a ``data`` attribute with ``start_time``/``end_time`` and
either ``price_per_kwh`` (EUR/kWh, current versions) or ``price_ct_per_kwh`` (ct/kWh,
older versions).

Option ``price_kind``:
* ``market`` (default): the sensor is the bare market price -> used as ``market_price`` and
  the tariff model formula turns it into buy/sell prices.
* ``consumer``: the sensor already is an all-in price (e.g. the "Total Price" sensor).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..engine.models import RawPrice
from .base import ProviderResult, parse_datetime, to_float, unit_factor

SOURCE = "epex_spot"


def parse(
    state: str | None, attributes: Mapping[str, Any], options: Mapping[str, Any] | None = None
) -> ProviderResult:
    options = options or {}
    kind = options.get("price_kind", "market")
    result = ProviderResult()
    factor = unit_factor(attributes.get("unit_of_measurement")) or 1.0
    state_value = to_float(state)
    result.current_value = None if state_value is None else state_value * factor

    data = attributes.get("data")
    if not isinstance(data, list) or not data:
        result.errors.append("epex_data_missing")
        return result
    for item in data:
        if not isinstance(item, Mapping):
            result.warnings.append("invalid_item")
            continue
        start = parse_datetime(item.get("start_time"))
        end = parse_datetime(item.get("end_time"))
        price: float | None
        if "price_per_kwh" in item:
            price = to_float(item.get("price_per_kwh"))
        elif "price_ct_per_kwh" in item:
            raw = to_float(item.get("price_ct_per_kwh"))
            price = None if raw is None else raw / 100
        elif "price_eur_per_mwh" in item:
            raw = to_float(item.get("price_eur_per_mwh"))
            price = None if raw is None else raw / 1000
        else:
            price = None
        if start is None or end is None or price is None or end <= start:
            result.warnings.append("invalid_item")
            continue
        if kind == "consumer":
            raw_price = RawPrice(start, end, consumer_price=price, source=SOURCE)
        else:
            raw_price = RawPrice(start, end, market_price=price, source=SOURCE)
        result.prices.append(raw_price)
    if not result.prices:
        result.errors.append("epex_no_valid_prices")
    result.prices.sort(key=lambda p: p.start)
    return result
