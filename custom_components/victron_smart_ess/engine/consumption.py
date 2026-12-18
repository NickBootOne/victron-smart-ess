"""Learned household consumption per quarter hour (issue #2).

Pure Python. The profile holds, per day type (weekday / weekend) and per local quarter of
the day (96 slots), the expected

* ``house`` load: household use without the EV charger, and
* ``net`` load: household use minus solar, the power the battery covers when it is idle.

Each completed quarter updates its slot with an exponential moving average, so recent
weeks count more and old ones fade out. The stored size is fixed (2 x 2 x 96 numbers plus
a count each), whatever the number of days the integration runs.

Household use is derived from the mapped meters: ``grid + pv - battery(AC) - ev``. The
battery sensor measures on the DC side, so it is converted with the one-way efficiency:
charging takes more from AC than reaches the battery, discharging delivers less.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

SLOTS = 96
DAY_TYPES = ("weekday", "weekend")
# Weight of a new quarter: 1/n while learning, never below ALPHA_MIN (about 3 weeks of
# memory per slot), so the profile follows the seasons.
ALPHA_MIN = 0.15
# A slot is trusted after this many measured quarters.
MIN_SAMPLES = 3
# A day type is ready when this share of its slots is trusted.
READY_SHARE = 0.75
# A quarter only counts when the meters covered at least this share of it.
MIN_COVERAGE = 0.5
QUARTER_S = 900.0


def quarter_index(local: datetime) -> int:
    """Slot of a local time: 0 = 00:00-00:15. DST days simply skip or repeat slots."""
    return local.hour * 4 + local.minute // 15


def day_type(day: date) -> str:
    return "weekend" if day.weekday() >= 5 else "weekday"


def house_load_w(
    grid_w: float | None,
    battery_dc_w: float | None,
    pv_w: float | None,
    ev_w: float | None,
    efficiency: float,
) -> float | None:
    """Household use from the meters, or None when a required reading is missing.

    ``grid_w`` positive = import, ``battery_dc_w`` positive = charging. Solar and the EV
    charger are optional: pass 0 when they are not configured, None when unknown.
    """
    if grid_w is None or battery_dc_w is None or pv_w is None or ev_w is None:
        return None
    one_way = math.sqrt(max(min(efficiency, 1.0), 0.01))
    battery_ac = battery_dc_w / one_way if battery_dc_w > 0 else battery_dc_w * one_way
    return max(grid_w + pv_w - battery_ac - ev_w, 0.0)


@dataclass(slots=True)
class Slot:
    house_w: float = 0.0
    net_w: float = 0.0
    count: int = 0

    def update(self, house_w: float, net_w: float) -> None:
        self.count += 1
        alpha = max(1.0 / self.count, ALPHA_MIN)
        self.house_w += alpha * (house_w - self.house_w)
        self.net_w += alpha * (net_w - self.net_w)


@dataclass(frozen=True, slots=True)
class Expected:
    house_w: float
    net_w: float


@dataclass(slots=True)
class ConsumptionProfile:
    slots: dict[str, list[Slot]] = field(
        default_factory=lambda: {t: [Slot() for _ in range(SLOTS)] for t in DAY_TYPES}
    )

    def add(self, local_start: datetime, house_w: float, net_w: float) -> None:
        """Learn one completed quarter (average powers in W)."""
        self.slots[day_type(local_start.date())][quarter_index(local_start)].update(house_w, net_w)

    def ready(self, kind: str) -> bool:
        trusted = sum(1 for s in self.slots[kind] if s.count >= MIN_SAMPLES)
        return trusted >= READY_SHARE * SLOTS

    def learned_quarters(self, kind: str) -> int:
        return sum(s.count for s in self.slots[kind])

    def expected(self, local_start: datetime) -> Expected | None:
        """Expected load for a local quarter, or None while its day type is not ready.

        A slot with too few samples (for example quarters in which the battery always
        charges) takes the average of the nearest trusted slots before and after it.
        """
        kind = day_type(local_start.date())
        if not self.ready(kind):
            return None
        slots = self.slots[kind]
        index = quarter_index(local_start)
        if slots[index].count >= MIN_SAMPLES:
            return Expected(slots[index].house_w, slots[index].net_w)
        near = [_nearest(slots, index, step) for step in (-1, 1)]
        found = [s for s in near if s is not None]
        return Expected(
            sum(s.house_w for s in found) / len(found),
            sum(s.net_w for s in found) / len(found),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            kind: [[round(s.house_w, 1), round(s.net_w, 1), s.count] for s in slots]
            for kind, slots in self.slots.items()
        }

    @classmethod
    def from_dict(cls, data: Any) -> ConsumptionProfile:
        """Load a stored profile; anything malformed starts that day type from scratch."""
        profile = cls()
        if not isinstance(data, dict):
            return profile
        for kind in DAY_TYPES:
            rows = data.get(kind)
            if not isinstance(rows, list) or len(rows) != SLOTS:
                continue
            try:
                profile.slots[kind] = [
                    Slot(float(house), float(net), max(int(count), 0)) for house, net, count in rows
                ]
            except TypeError, ValueError:
                profile.slots[kind] = [Slot() for _ in range(SLOTS)]
        return profile


def _nearest(slots: list[Slot], index: int, step: int) -> Slot | None:
    for offset in range(1, SLOTS):
        slot = slots[(index + step * offset) % SLOTS]
        if slot.count >= MIN_SAMPLES:
            return slot
    return None


@dataclass(slots=True)
class QuarterAccumulator:
    """Averages the readings within one quarter; returns the result when it ends."""

    start: datetime | None = None
    house_ws: float = 0.0
    net_ws: float = 0.0
    seconds: float = 0.0

    def add(
        self, quarter_start: datetime, house_w: float | None, pv_w: float | None, seconds: float
    ) -> tuple[datetime, float, float] | None:
        """Add a reading valid for ``seconds``; returns (start, house, net) of a finished quarter."""
        finished = None
        if self.start is not None and quarter_start != self.start:
            if self.seconds >= MIN_COVERAGE * QUARTER_S:
                finished = (
                    self.start,
                    self.house_ws / self.seconds,
                    self.net_ws / self.seconds,
                )
            self.house_ws = self.net_ws = self.seconds = 0.0
        self.start = quarter_start
        if house_w is not None and pv_w is not None and 0 < seconds <= QUARTER_S:
            self.house_ws += house_w * seconds
            self.net_ws += (house_w - pv_w) * seconds
            self.seconds += seconds
        return finished
