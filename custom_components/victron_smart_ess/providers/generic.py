"""Generic configurable price sensor.

Supports any sensor whose state is a price (EUR/kWh, ct/kWh or EUR/MWh) and, optionally,
a forecast list in an attribute. Options:

* ``forecast_attribute``: attribute holding a list of dicts (e.g. ``raw_today`` for
  Nord Pool, ``prices`` for others). Multiple attributes may be given comma separated.
* ``start_key`` / ``end_key`` / ``value_key``: keys inside the items (dot paths allowed).
* ``price_kind``: ``consumer`` (default, all-in price) or ``market``.
* ``scale``: explicit factor to EUR/kWh; defaults to the sensor unit.

Without a forecast only the current price is known: the planner then has a single
quarter, so only the absolute cheap price rule can act. This is shown in the UI.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from ..engine.models import RawPrice
from .base import ProviderResult, dig, parse_datetime, to_float, unit_factor

SOURCE = "generic"


def parse(
    state: str | None, attributes: Mapping[str, Any], options: Mapping[str, Any] | None = None
) -> ProviderResult:
    options = options or {}
    result = ProviderResult()
    scale = to_float(options.get("scale")) or unit_factor(attributes.get("unit_of_measurement"))
    if scale is None:
        result.errors.append("unknown_unit")
        return result
    kind = options.get("price_kind", "consumer")
    state_value = to_float(state)
    result.current_value = None if state_value is None else state_value * scale

    start_key = options.get("start_key") or "start"
    end_key = options.get("end_key") or "end"
    value_key = options.get("value_key") or "value"
    attr_names = [
        a.strip() for a in str(options.get("forecast_attribute") or "").split(",") if a.strip()
    ]

    def build(start: Any, end: Any, price: float) -> RawPrice:
        if kind == "market":
            return RawPrice(start, end, market_price=price, source=SOURCE)
        return RawPrice(start, end, consumer_price=price, source=SOURCE)

    for attr in attr_names:
        items = attributes.get(attr)
        if not isinstance(items, list):
            result.warnings.append(f"attribute_missing:{attr}")
            continue
        for item in items:
            if not isinstance(item, Mapping):
                continue
            start = parse_datetime(dig(item, start_key))
            end = parse_datetime(dig(item, end_key))
            value = to_float(dig(item, value_key))
            if start is None or value is None:
                result.warnings.append("invalid_item")
                continue
            if end is None or end <= start:
                end = start + timedelta(hours=1)
            result.prices.append(build(start, end, value * scale))

    if not result.prices:
        if not attr_names:
            result.warnings.append("no_forecast_configured")
        if result.current_value is None:
            result.errors.append("price_unavailable")
    result.prices.sort(key=lambda p: p.start)
    return result
