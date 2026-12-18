"""Stores the learned household consumption profile (see ``engine/consumption.py``).

The stored data has a fixed size (two day types x 96 quarters), about 10 KB, however
long the integration runs. Raw readings are never kept.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN
from ..engine.consumption import ConsumptionProfile, Expected, QuarterAccumulator

CONSUMPTION_VERSION = 1
MAX_SAMPLE_GAP_S = 300


class ConsumptionTracker:
    def __init__(self, hass: HomeAssistant | None, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] | None = (
            Store(hass, CONSUMPTION_VERSION, f"{DOMAIN}.{entry_id}.consumption") if hass else None
        )
        self.profile = ConsumptionProfile()
        self._quarter = QuarterAccumulator()
        self._last: datetime | None = None

    async def async_load(self) -> None:
        if self._store is None:
            return
        data = await self._store.async_load() or {}
        self.profile = ConsumptionProfile.from_dict(data.get("profile"))

    def _schedule_save(self) -> None:
        if self._store is not None:
            self._store.async_delay_save(lambda: {"profile": self.profile.to_dict()}, 300)

    async def async_remove(self) -> None:
        if self._store is not None:
            await self._store.async_remove()

    def reset(self) -> None:
        self.profile = ConsumptionProfile()
        self._quarter = QuarterAccumulator()
        self._last = None
        self._schedule_save()

    def add(self, local_now: datetime, house_w: float | None, pv_w: float | None) -> None:
        """Add the readings of one update; ``local_now`` in the installation's time zone.

        The readings count for the time since the previous update (at most 5 minutes), the
        same way the daily history integrates battery power.
        """
        seconds = 0.0 if self._last is None else (local_now - self._last).total_seconds()
        self._last = local_now
        if seconds > MAX_SAMPLE_GAP_S:
            seconds = 0.0
        start = local_now.replace(minute=local_now.minute - local_now.minute % 15, second=0)
        start = start.replace(microsecond=0)
        finished = self._quarter.add(start, house_w, pv_w, seconds)
        if finished is not None:
            quarter_start, house, net = finished
            self.profile.add(quarter_start, house, net)
            self._schedule_save()

    def expected(self, starts: list[datetime], tz: Any) -> dict[datetime, Expected]:
        """Expected load for each quarter start (UTC), where the profile knows it."""
        result: dict[datetime, Expected] = {}
        for start in starts:
            value = self.profile.expected(start.astimezone(tz))
            if value is not None:
                result[start] = value
        return result

    def summary(self, today: datetime, tz: Any) -> dict[str, Any]:
        """Data basis and today's expected household use, for the card."""
        day_start = today.astimezone(tz).replace(hour=0, minute=0, second=0, microsecond=0)
        starts = [day_start + timedelta(minutes=15 * i) for i in range(96)]
        expected = [self.profile.expected(s) for s in starts]
        known = [e.house_w for e in expected if e is not None]
        return {
            "ready": {k: self.profile.ready(k) for k in ("weekday", "weekend")},
            # one day = 96 quarters; shown as "learned from about N days"
            "days": {
                k: round(self.profile.learned_quarters(k) / 96, 1) for k in ("weekday", "weekend")
            },
            "today_kwh": round(sum(known) * 0.25 / 1000, 1) if len(known) == 96 else None,
        }
