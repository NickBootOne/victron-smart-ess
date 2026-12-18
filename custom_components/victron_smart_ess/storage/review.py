"""Stores planned versus actual per quarter for yesterday and today (issue #23).

At most two local days of quarter records are kept (about 200 small records), so the
store does not grow with the number of days the integration runs.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN
from ..engine.review import Observation, QuarterRecord, QuarterReview, summarise

REVIEW_VERSION = 1


class ReviewTracker:
    def __init__(self, hass: HomeAssistant | None, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] | None = (
            Store(hass, REVIEW_VERSION, f"{DOMAIN}.{entry_id}.review") if hass else None
        )
        self.records: dict[str, QuarterRecord] = {}
        self._review = QuarterReview()
        self._last: datetime | None = None

    async def async_load(self) -> None:
        if self._store is None:
            return
        data = await self._store.async_load() or {}
        for raw in data.get("records", []):
            try:
                record = QuarterRecord.from_dict(raw)
            except KeyError, TypeError, ValueError:
                continue
            self.records[record.start] = record

    async def async_remove(self) -> None:
        if self._store is not None:
            await self._store.async_remove()

    def _schedule_save(self) -> None:
        if self._store is not None:
            self._store.async_delay_save(
                lambda: {"records": [r.as_dict() for r in self.records.values()]}, 120
            )

    def observe(
        self,
        now: datetime,
        quarter: tuple[datetime, datetime] | None,
        planned: tuple[str, int | None, float | None, float | None],
        seen: dict[str, Any],
        tz: Any,
    ) -> None:
        """Add one update. ``quarter`` is (start, end) of the running quarter, if priced."""
        seconds = 0.0 if self._last is None else (now - self._last).total_seconds()
        self._last = now
        if quarter is None:
            return
        finished = self._review.observe(
            quarter[0], quarter[1], planned, Observation(seconds=seconds, **seen)
        )
        if finished is not None:
            self.records[finished.start] = finished
            self._prune(now, tz)
            self._schedule_save()

    def _prune(self, now: datetime, tz: Any) -> None:
        local = now.astimezone(tz)
        yesterday = (local - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        for key in [k for k in self.records if datetime.fromisoformat(k) < yesterday]:
            del self.records[key]

    def report(self, now: datetime, tz: Any) -> dict[str, Any]:
        """Records of yesterday and today (including the running quarter) with summaries."""
        records = dict(self.records)
        running = self._review.running()
        if running is not None:
            records[running.start] = running
        today = now.astimezone(tz).date()
        days: dict[str, list[QuarterRecord]] = {"yesterday": [], "today": []}
        for record in sorted(records.values(), key=lambda r: r.start):
            day = datetime.fromisoformat(record.start).astimezone(tz).date()
            if day == today:
                days["today"].append(record)
            elif day == today - timedelta(days=1):
                days["yesterday"].append(record)
        return {
            name: {
                "records": [r.as_dict() for r in items],
                "summary": summarise([r for r in items if r is not running]),
            }
            for name, items in days.items()
        }
