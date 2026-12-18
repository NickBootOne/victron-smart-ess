"""Planned versus actual per quarter (issue #23).

Pure Python. When a quarter starts, the plan for it is frozen (later re-planning does not
change what was planned). During the quarter every update adds what really happened: the
decided action, the battery power and the SoC. When the next quarter starts the record
is finished, with the reasons the action differed from the plan.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

# Reasons kept per quarter (the first ones seen).
MAX_CAUSES = 4
# Seconds of one update counted at most (longer gaps: Home Assistant was not running).
MAX_STEP_S = 300.0


@dataclass(slots=True)
class QuarterRecord:
    start: str
    end: str
    buy: float | None
    sell: float | None
    planned_action: str
    planned_power_w: int | None
    actual_action: str | None = None
    battery_w: float | None = None
    soc_start: float | None = None
    soc_end: float | None = None
    simulated: bool = False
    causes: list[str] = field(default_factory=list)

    @property
    def as_planned(self) -> bool | None:
        if self.actual_action is None:
            return None
        return self.actual_action == self.planned_action and not self.simulated

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "buy": self.buy,
            "sell": self.sell,
            "planned_action": self.planned_action,
            "planned_power_w": self.planned_power_w,
            "actual_action": self.actual_action,
            "battery_w": None if self.battery_w is None else round(self.battery_w),
            "soc_start": self.soc_start,
            "soc_end": self.soc_end,
            "simulated": self.simulated,
            "causes": list(self.causes),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> QuarterRecord:
        return cls(
            start=str(data["start"]),
            end=str(data["end"]),
            buy=data.get("buy"),
            sell=data.get("sell"),
            planned_action=str(data.get("planned_action", "idle")),
            planned_power_w=data.get("planned_power_w"),
            actual_action=data.get("actual_action"),
            battery_w=data.get("battery_w"),
            soc_start=data.get("soc_start"),
            soc_end=data.get("soc_end"),
            simulated=bool(data.get("simulated", False)),
            causes=[str(c) for c in data.get("causes", [])][:MAX_CAUSES],
        )


@dataclass(frozen=True, slots=True)
class Observation:
    """What happened during one update."""

    action: str  # decided action: charge, sell, idle or none
    reason: str  # decision reason code
    blocked: tuple[str, ...]  # safety or limit codes that blocked the plan
    battery_w: float | None
    soc: float | None
    seconds: float
    simulation: bool


@dataclass(slots=True)
class QuarterReview:
    """Builds the record of the running quarter."""

    record: QuarterRecord | None = None
    _actions: dict[str, float] = field(default_factory=dict)
    _battery_ws: float = 0.0
    _battery_s: float = 0.0

    def observe(
        self,
        start: datetime,
        end: datetime,
        planned: tuple[str, int | None, float | None, float | None],
        seen: Observation,
    ) -> QuarterRecord | None:
        """Add one update; returns the finished record when a new quarter has started.

        ``planned`` is (action, grid setpoint, buy, sell) of the quarter in the current
        plan; only its value at the first update of the quarter counts.
        """
        finished = None
        key = start.isoformat()
        if self.record is None or self.record.start != key:
            finished = self._finish()
            action, power, buy, sell = planned
            self.record = QuarterRecord(
                start=key,
                end=end.isoformat(),
                buy=buy,
                sell=sell,
                planned_action=action,
                planned_power_w=power,
                soc_start=seen.soc,
            )
            self._actions = {}
            self._battery_ws = self._battery_s = 0.0
        record = self.record
        step = min(max(seen.seconds, 0.0), MAX_STEP_S) or 1.0
        action = seen.action if seen.action != "none" else "idle"
        self._actions[action] = self._actions.get(action, 0.0) + step
        if seen.battery_w is not None:
            self._battery_ws += seen.battery_w * step
            self._battery_s += step
        if seen.soc is not None:
            record.soc_end = seen.soc
            if record.soc_start is None:
                record.soc_start = seen.soc
        record.simulated = record.simulated or seen.simulation
        if seen.action != record.planned_action or seen.simulation:
            for cause in ("simulation",) if seen.simulation else (seen.reason, *seen.blocked):
                if cause and cause not in record.causes and len(record.causes) < MAX_CAUSES:
                    record.causes.append(cause)
        return finished

    def finish_if_ended(self, now: datetime) -> QuarterRecord | None:
        """Finish the running quarter once its end has passed, even without a new one."""
        if self.record is None or datetime.fromisoformat(self.record.end) > now:
            return None
        finished = self._finish()
        self.record = None
        self._actions = {}
        self._battery_ws = self._battery_s = 0.0
        return finished

    def to_dict(self) -> dict[str, Any] | None:
        """The running quarter, so a restart within (or after) it loses nothing."""
        if self.record is None:
            return None
        return {
            "record": self.record.as_dict(),
            "actions": dict(self._actions),
            "battery_ws": self._battery_ws,
            "battery_s": self._battery_s,
        }

    @classmethod
    def from_dict(cls, data: Any) -> QuarterReview:
        try:
            return cls(
                record=QuarterRecord.from_dict(data["record"]),
                _actions={str(k): float(v) for k, v in data["actions"].items()},
                _battery_ws=float(data["battery_ws"]),
                _battery_s=float(data["battery_s"]),
            )
        except AttributeError, KeyError, TypeError, ValueError:
            return cls()

    def _finish(self) -> QuarterRecord | None:
        record = self.record
        if record is None or not self._actions:
            return None
        record.actual_action = max(self._actions, key=self._actions.__getitem__)
        record.battery_w = self._battery_ws / self._battery_s if self._battery_s else None
        if record.actual_action == record.planned_action and not record.simulated:
            record.causes = []
        return record

    def running(self) -> QuarterRecord | None:
        """The running quarter so far (not yet finished), for display."""
        if self.record is None or not self._actions:
            return None
        snapshot = QuarterRecord.from_dict(self.record.as_dict())
        snapshot.actual_action = max(self._actions, key=self._actions.__getitem__)
        snapshot.battery_w = self._battery_ws / self._battery_s if self._battery_s else None
        return snapshot


def summarise(records: list[QuarterRecord]) -> dict[str, Any]:
    """Quarters done as planned and the most frequent reasons for the others."""
    done = [r for r in records if r.actual_action is not None]
    causes: Counter[str] = Counter()
    for record in done:
        if record.as_planned is False:
            causes.update(record.causes or ["unknown"])
    return {
        "quarters": len(done),
        "as_planned": sum(1 for r in done if r.as_planned),
        "causes": causes.most_common(5),
    }
