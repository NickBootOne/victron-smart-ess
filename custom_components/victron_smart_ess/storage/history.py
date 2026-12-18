"""Compact daily history (one small record per day, at most ~2 years kept).

Only measured data is recorded; costs and revenues are *calculated* from measured meter
deltas and the price of the quarter in which they occurred. Values are labelled as such in
the UI. Grid import/export are site totals and are NOT attributed to the battery.

Battery savings (issue #3) are calculated separately per day by ``engine/savings.py`` and
kept under ``savings``. Days recorded before that existed have no savings entry, so they
show as unknown instead of 0.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN
from ..engine.savings import MAX_GAP_S, Interval, Ledger, day_summary, empty_result

HISTORY_VERSION = 1
MAX_DAYS = 800
MAX_INTEGRATION_GAP_S = 300

FIELDS = (
    "grid_import_kwh",
    "grid_export_kwh",
    "import_cost_eur",
    "export_revenue_eur",
    "battery_charged_kwh",
    "battery_discharged_kwh",
    "charge_minutes",
    "sell_minutes",
)


@dataclass(slots=True)
class Sample:
    day: str  # local date ISO
    timestamp: float
    grid_import_total_kwh: float | None
    grid_export_total_kwh: float | None
    battery_power_w: float | None  # positive = charging
    buy: float | None
    sell: float | None
    action: str  # executed action ("charge", "sell", "idle", "none")
    active: bool  # hardware actually controlled (not simulation)
    grid_power_w: float | None = None  # positive = import
    efficiency: float = 1.0  # round trip
    wear: float = 0.0  # EUR per discharged kWh
    usable_kwh: float | None = None  # energy in the battery above the house floor


class HistoryTracker:
    def __init__(self, hass: HomeAssistant | None, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] | None = (
            Store(hass, HISTORY_VERSION, f"{DOMAIN}.{entry_id}.history") if hass else None
        )
        self.days: dict[str, dict[str, float]] = {}
        self._last: Sample | None = None
        # Time of the last sample before a restart: a long downtime breaks the cost basis.
        self._last_ts: float | None = None
        self._meters: dict[str, float] = {}
        self.savings: dict[str, dict[str, float]] = {}
        self.ledger = Ledger()

    async def async_load(self) -> None:
        if self._store is None:
            return
        data = await self._store.async_load() or {}
        self.days = {
            k: {f: float(v.get(f, 0.0)) for f in FIELDS} for k, v in data.get("days", {}).items()
        }
        self._meters = {k: float(v) for k, v in data.get("meters", {}).items()}
        empty = empty_result()
        for day, raw in (data.get("savings") or {}).items():
            try:
                self.savings[day] = {f: float(raw.get(f, 0.0)) for f in empty}
            except AttributeError, TypeError, ValueError:
                continue
        self.ledger = Ledger.from_dict(data.get("ledger"))
        last_ts = data.get("last_ts")
        self._last_ts = float(last_ts) if isinstance(last_ts, (int, float)) else None

    def schedule_save(self) -> None:
        if self._store is not None:
            self._store.async_delay_save(
                lambda: {
                    "days": self.days,
                    "meters": self._meters,
                    "savings": self.savings,
                    "ledger": self.ledger.to_dict(),
                    "last_ts": self._last.timestamp if self._last else self._last_ts,
                },
                60,
            )

    async def async_remove(self) -> None:
        if self._store is not None:
            await self._store.async_remove()

    def _day(self, day: str) -> dict[str, float]:
        if day not in self.days:
            self.days[day] = dict.fromkeys(FIELDS, 0.0)
            for old in sorted(self.days)[:-MAX_DAYS]:
                del self.days[old]
        return self.days[day]

    def _delta(self, key: str, total: float | None) -> float:
        if total is None:
            return 0.0
        previous = self._meters.get(key)
        self._meters[key] = total
        if previous is None or total < previous:  # first sample or meter reset
            return 0.0
        delta = total - previous
        return delta if delta < 50 else 0.0  # ignore implausible jumps

    def add(self, sample: Sample) -> None:
        record = self._day(sample.day)
        imported = self._delta("import", sample.grid_import_total_kwh)
        exported = self._delta("export", sample.grid_export_total_kwh)
        record["grid_import_kwh"] += imported
        record["grid_export_kwh"] += exported
        if sample.buy is not None:
            record["import_cost_eur"] += imported * sample.buy
        if sample.sell is not None:
            record["export_revenue_eur"] += exported * sample.sell
        last = self._last
        if last is None and (
            self._last_ts is None or not 0 < sample.timestamp - self._last_ts <= MAX_GAP_S
        ):
            # First sample after a (re)start: what the battery did meanwhile is unknown.
            self.ledger.invalidate()
        if last is not None:
            gap = sample.timestamp - last.timestamp
            self._book_savings(last, gap)
            if 0 < gap <= MAX_INTEGRATION_GAP_S:
                if last.battery_power_w is not None:
                    energy = last.battery_power_w * gap / 3_600_000
                    if energy > 0:
                        record["battery_charged_kwh"] += energy
                    else:
                        record["battery_discharged_kwh"] += -energy
                if last.active and last.action == "charge":
                    record["charge_minutes"] += gap / 60
                elif last.active and last.action == "sell":
                    record["sell_minutes"] += gap / 60
        self.ledger.seed(sample.usable_kwh)
        self._last = sample

    def _book_savings(self, last: Sample, gap: float) -> None:
        """Book the interval since ``last`` into the savings of the day it started."""
        if last.day not in self.savings:
            self.savings[last.day] = empty_result()
            for old in sorted(self.savings)[:-MAX_DAYS]:
                del self.savings[old]
        self.ledger.add(
            self.savings[last.day],
            Interval(
                seconds=gap,
                grid_w=last.grid_power_w,
                battery_dc_w=last.battery_power_w,
                buy=last.buy,
                sell=last.sell,
                selling=last.active and last.action == "sell",
            ),
            efficiency=last.efficiency,
            wear=last.wear,
        )

    def summary(self, day_seconds: dict[str, float] | None = None) -> dict[str, Any]:
        """Daily records and savings; ``day_seconds`` gives the length of DST days."""
        days = {k: {f: round(v, 4) for f, v in rec.items()} for k, rec in sorted(self.days.items())}
        lengths = day_seconds or {}
        savings = {
            k: day_summary(rec, seconds=lengths.get(k, 86_400.0))
            for k, rec in sorted(self.savings.items())
        }
        return {"days": days, "fields": list(FIELDS), "savings": savings}
