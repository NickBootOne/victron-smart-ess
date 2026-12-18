"""Core data models shared by providers, the trading engine and the coordinator.

This module must not import Home Assistant. All datetimes are timezone-aware.
All prices are in EUR per kWh.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class Action(StrEnum):
    """Physical action requested from the Victron ESS."""

    CHARGE = "charge"
    SELL = "sell"
    IDLE = "idle"  # normal ESS operation at the normal grid setpoint
    NONE = "none"  # integration does not control (off)


@dataclass(frozen=True, slots=True)
class RawPrice:
    """A price interval as normalised by a provider, before the tariff model.

    Providers only normalise *units* and *time*; they do not decide which price is
    the buy or sell price. That is the job of :mod:`engine.tariff`.
    """

    start: datetime
    end: datetime
    # All-in consumer price incl. energy tax and VAT (e.g. Zonneplan price_tax_included).
    consumer_price: float | None = None
    # Consumer price excluding energy tax (e.g. Zonneplan price_tax_excluded).
    consumer_price_excl_tax: float | None = None
    # Wholesale day-ahead market price, excl. VAT (e.g. EPEX Spot).
    market_price: float | None = None
    # Feed-in compensation as supplied by the provider (e.g. Zonneplan return_price).
    return_price: float | None = None
    currency: str = "EUR"
    source: str = ""


@dataclass(frozen=True, slots=True)
class PriceSlot:
    """A priced time interval after applying the tariff model (EUR/kWh)."""

    start: datetime
    end: datetime
    buy: float | None
    sell: float | None
    market: float | None = None
    source: str = ""
    # Human readable explanation of the components used for buy/sell.
    buy_basis: str = ""
    sell_basis: str = ""

    @property
    def duration_h(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0


@dataclass(slots=True)
class PlanSlot:
    """One quarter hour in the plan, as shown on the dashboard."""

    start: datetime
    end: datetime
    buy: float | None
    sell: float | None
    action: Action = Action.IDLE
    candidate: Action | None = None  # ranked candidate before financial checks
    reasons: list[str] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)
    margin: float | None = None  # EUR/kWh estimated
    power_w: int = 0  # expected grid setpoint for the action
    override: str | None = None
    past: bool = False
    # Lower SoC at which this charge quarter stops (solar-aware daily target); None means
    # the normal maximum charge SoC applies.
    charge_limit_soc: float | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "buy": self.buy,
            "sell": self.sell,
            "action": str(self.action),
            "candidate": str(self.candidate) if self.candidate else None,
            "reasons": list(self.reasons),
            "rejected": list(self.rejected),
            "margin": None if self.margin is None else round(self.margin, 5),
            "power_w": self.power_w,
            "override": self.override,
            "past": self.past,
            "charge_limit_soc": self.charge_limit_soc,
        }


@dataclass(slots=True)
class DaySummary:
    date: str
    complete: bool
    slots: int
    avg_buy: float | None
    avg_sell: float | None
    min_buy: float | None
    max_buy: float | None
    min_sell: float | None
    max_sell: float | None
    charge_quarters: int
    sell_quarters: int
    expected_margin_eur: float | None
    # Why no charging is planned (None when charging is planned or prices are missing),
    # with the best value found and the limit it had to meet.
    no_charge_reason: str | None = None
    no_charge_value: float | None = None
    no_charge_limit: float | None = None
    # Solar-aware grid charge target (None when the feature is off).
    charge_target_soc: float | None = None
    charge_target_reason: str | None = None
    expected_solar_kwh: float | None = None

    def as_dict(self) -> dict[str, object]:
        return {k: getattr(self, k) for k in self.__slots__}  # type: ignore[attr-defined]


@dataclass(slots=True)
class Plan:
    created: datetime
    slots: list[PlanSlot]
    days: list[DaySummary]
    tomorrow_available: bool
    soc_forecast: list[tuple[datetime, float]] | None = None
    notes: list[str] = field(default_factory=list)
    # First expected "full" or "empty" moment from the forecast (see engine/eta.py).
    soc_eta: dict[str, Any] | None = None

    def slot_at(self, moment: datetime) -> PlanSlot | None:
        for slot in self.slots:
            if slot.start <= moment < slot.end:
                return slot
        return None

    def next_action(self, moment: datetime, action: Action) -> PlanSlot | None:
        for slot in self.slots:
            if slot.end > moment and slot.action == action and slot.start > moment:
                return slot
        return None

    def as_dict(self) -> dict[str, object]:
        return {
            "created": self.created.isoformat(),
            "slots": [s.as_dict() for s in self.slots],
            "days": [d.as_dict() for d in self.days],
            "tomorrow_available": self.tomorrow_available,
            "soc_forecast": (
                None
                if self.soc_forecast is None
                else [[t.isoformat(), round(v, 1)] for t, v in self.soc_forecast]
            ),
            "notes": list(self.notes),
            "soc_eta": self.soc_eta,
        }
