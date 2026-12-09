"""Provider base: shared parsing helpers and the provider result type.

A provider turns the state + attributes of a Home Assistant price entity into a list of
:class:`RawPrice` objects. Providers never import Home Assistant; the coordinator passes
plain values so every provider is unit-testable with fixtures.

To add a provider: create a module with a ``parse(state, attributes, options) ->
ProviderResult`` function and register it in ``providers/__init__.py``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from ..engine.models import RawPrice


@dataclass(slots=True)
class ProviderResult:
    prices: list[RawPrice] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    current_value: float | None = None  # value of the entity state, normalised

    @property
    def ok(self) -> bool:
        return not self.errors and bool(self.prices)


UNIT_FACTORS: dict[str, float] = {
    "eur/kwh": 1.0,
    "€/kwh": 1.0,
    "ct/kwh": 0.01,
    "cent/kwh": 0.01,
    "c/kwh": 0.01,
    "eur/mwh": 0.001,
    "€/mwh": 0.001,
}


def unit_factor(unit: str | None) -> float | None:
    """Return the factor to convert ``unit`` to EUR/kWh, or None if unsupported."""
    if not unit:
        return None
    return UNIT_FACTORS.get(unit.replace(" ", "").lower())


def parse_datetime(value: Any) -> datetime | None:
    """Parse ISO strings / datetimes / epoch seconds into aware datetimes (UTC if naive)."""
    if isinstance(value, datetime):
        result = value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        seconds = value / 1000 if value > 1e11 else value
        return datetime.fromtimestamp(seconds, UTC)
    elif isinstance(value, str) and value:
        text = value.strip().replace("Z", "+00:00")
        try:
            result = datetime.fromisoformat(text)
        except ValueError:
            return None
    else:
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result


def to_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(",", "."))
        except ValueError:
            return None
    return None


def dig(item: Mapping[str, Any], path: str) -> Any:
    """Return ``item[a][b]`` for path ``a.b``; None when missing."""
    current: Any = item
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current
