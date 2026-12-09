"""Energy price providers.

Every provider normalises its source into :class:`engine.models.RawPrice` in EUR/kWh.
The trading engine never sees provider specific data structures.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from ..engine.models import RawPrice
from . import epex, generic, zonneplan
from .base import ProviderResult

PROVIDER_ZONNEPLAN = "zonneplan"
PROVIDER_EPEX = "epex_spot"
PROVIDER_GENERIC = "generic"

Parser = Callable[[str | None, Mapping[str, Any], Mapping[str, Any] | None], ProviderResult]

PROVIDERS: dict[str, Parser] = {
    PROVIDER_ZONNEPLAN: zonneplan.parse,
    PROVIDER_EPEX: epex.parse,
    PROVIDER_GENERIC: generic.parse,
}


def parse_prices(
    provider: str,
    state: str | None,
    attributes: Mapping[str, Any],
    options: Mapping[str, Any] | None,
    now: datetime,
) -> ProviderResult:
    """Parse a price entity. Falls back to the current state for the current quarter only."""
    parser = PROVIDERS.get(provider)
    if parser is None:
        return ProviderResult(errors=[f"unknown_provider:{provider}"])
    result = parser(state, attributes, options)
    covered = any(p.start <= now < p.end for p in result.prices)
    if not covered and result.current_value is not None and provider == PROVIDER_GENERIC:
        start = now.replace(minute=now.minute - now.minute % 15, second=0, microsecond=0)
        kind = (options or {}).get("price_kind", "consumer")
        price = result.current_value
        result.prices.append(
            RawPrice(
                start,
                start + timedelta(minutes=15),
                consumer_price=price if kind != "market" else None,
                market_price=price if kind == "market" else None,
                source="current_state",
            )
        )
        result.prices.sort(key=lambda p: p.start)
        result.errors = [e for e in result.errors if e != "price_unavailable"]
    return result


def merge_sell_prices(buy: list[RawPrice], sell: list[RawPrice]) -> list[RawPrice]:
    """Use a separate entity's prices as provider feed-in price (``return_price``)."""
    merged: list[RawPrice] = []
    for price in buy:
        other = next((p for p in sell if p.start <= price.start < p.end), None)
        if other is None:
            merged.append(replace(price, return_price=None))
            continue
        value = other.consumer_price if other.consumer_price is not None else other.market_price
        merged.append(replace(price, return_price=value))
    return merged
