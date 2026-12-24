"""What the battery saves compared with the same house without a battery (issue #3).

Pure Python. Calculated, not measured: every interval compares the grid cost with the
cost of the same household use and solar production without the battery, at the prices
of that moment.

- ``grid`` is the measured grid power (positive = import), ``battery_ac`` the battery
  power on the AC side (positive = charging). Without the battery the grid would carry
  ``grid - battery_ac``.
- Cost of a grid flow: import at the buy price, export earns the sell price. While
  netting applies, the sell price equals the buy price and the same formula holds.
- Charging is not a result yet: what it cost (grid energy, or solar export given up) goes
  into the value of the energy in the battery. Discharging books what it saves minus the
  average value of the energy it used. So charging today and using it tomorrow shows the
  result on the day it is used, never a loss and then a profit.
- Conversion losses are included because stored energy is counted on the DC side.
- Wear (``battery_wear_cost`` per discharged kWh) is kept apart.
- Discharging during a sell action counts as trading, any other discharge as own use.
- The electricity cost with and without the battery is also kept, as plain cash flow: what
  the grid cost in each interval, and what it would have cost. Their difference contains
  energy that was charged but not used yet, so per day it can differ from the result above.
- Energy that was already in the battery when tracking began has no known cost and is
  left out; a day counts as complete only when almost all of it was tracked.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Seconds of one interval counted at most; longer gaps make the day incomplete.
MAX_GAP_S = 300.0
# Share of a day that may be missing before the day is marked incomplete.
MISSING_SHARE = 0.02
DAY_S = 86_400.0

RESULT_FIELDS = (
    "trading_eur",
    "self_use_eur",
    "wear_eur",
    "discharged_kwh",
    "tracked_s",
    # Grid cost with the battery (as it was) and without it, over ``compared_s`` seconds.
    # Days recorded before these existed have ``compared_s`` 0 and show as unknown.
    "cost_with_eur",
    "cost_without_eur",
    "compared_s",
)


def grid_cost(grid_w: float, buy: float, sell: float, seconds: float) -> float:
    """Cost of a grid flow in EUR (negative = revenue)."""
    kwh = grid_w * seconds / 3_600_000
    return kwh * buy if kwh >= 0 else kwh * sell


def battery_ac_w(battery_dc_w: float, efficiency: float) -> float:
    """AC side of the battery: charging takes more, discharging delivers less."""
    one_way = max(efficiency, 0.01) ** 0.5
    return battery_dc_w / one_way if battery_dc_w >= 0 else battery_dc_w * one_way


@dataclass(frozen=True, slots=True)
class Interval:
    seconds: float
    grid_w: float | None
    battery_dc_w: float | None
    buy: float | None
    sell: float | None
    selling: bool  # an executed sell action (not simulated)


@dataclass(slots=True)
class Ledger:
    """Energy in the battery and what it cost, plus the results per day.

    ``stored_kwh``/``stored_eur`` is energy of known cost; ``unknown_kwh`` is energy
    charged while no price or grid reading was available. Discharging always depletes
    both in proportion, so the cost basis follows the battery even when a result cannot
    be booked.
    """

    stored_kwh: float = 0.0  # DC side
    stored_eur: float = 0.0
    unknown_kwh: float = 0.0
    # False until the energy already in the battery is known (see ``seed``).
    seeded: bool = False

    def invalidate(self) -> None:
        """Battery movement unknown (no battery reading, Home Assistant down): start over.

        Energy charged before is left out instead of being valued at a stale cost.
        """
        self.stored_kwh = self.stored_eur = self.unknown_kwh = 0.0
        self.seeded = False

    def seed(self, usable_kwh: float | None) -> None:
        """After a start or reset: the usable energy already in the battery has no known cost.

        ``usable_kwh`` is the energy above the house floor (from SoC and capacity). It is
        added once as unknown-cost energy, so discharges exclude its share instead of
        valuing everything at the cost of what was charged later.
        """
        if self.seeded or usable_kwh is None:
            return
        tracked = self.stored_kwh + self.unknown_kwh
        self.unknown_kwh += max(usable_kwh - tracked, 0.0)
        self.seeded = True

    def add(self, day: dict[str, float], step: Interval, *, efficiency: float, wear: float) -> None:
        """Book one interval into ``day`` (a dict with ``RESULT_FIELDS``)."""
        if step.seconds <= 0:
            return
        if step.seconds > MAX_GAP_S or step.battery_dc_w is None:
            self.invalidate()
            return  # not tracked: the day can become incomplete
        dc = float(step.battery_dc_w)
        dc_kwh = abs(dc) * step.seconds / 3_600_000
        priced = None not in (step.grid_w, step.buy, step.sell)
        saved = 0.0
        if priced:
            grid = float(step.grid_w)  # type: ignore[arg-type]
            buy = float(step.buy)  # type: ignore[arg-type]
            sell = float(step.sell)  # type: ignore[arg-type]
            ac = battery_ac_w(dc, efficiency)
            # Money the battery saved (positive) or cost (negative) in this interval.
            cost_with = grid_cost(grid, buy, sell, step.seconds)
            cost_without = grid_cost(grid - ac, buy, sell, step.seconds)
            saved = cost_without - cost_with
            day["tracked_s"] += step.seconds
            day["cost_with_eur"] += cost_with
            day["cost_without_eur"] += cost_without
            day["compared_s"] += step.seconds
        if dc >= 0:
            if priced:
                self.stored_kwh += dc_kwh
                self.stored_eur -= saved
            else:
                self.unknown_kwh += dc_kwh
            return
        total = self.stored_kwh + self.unknown_kwh
        used = min(dc_kwh, total)
        known = used * self.stored_kwh / total if total > 1e-9 else 0.0
        average = self.stored_eur / self.stored_kwh if self.stored_kwh > 1e-9 else 0.0
        self.stored_kwh -= known
        self.stored_eur -= average * known
        self.unknown_kwh = max(self.unknown_kwh - (used - known), 0.0)
        if not priced:
            return
        # Energy of unknown cost (charged without a price, or already in the battery
        # before tracking began) is left out instead of being counted as a saving.
        result = saved * known / dc_kwh - average * known if dc_kwh > 0 else 0.0
        day["trading_eur" if step.selling else "self_use_eur"] += result
        day["wear_eur"] += wear * dc_kwh
        day["discharged_kwh"] += dc_kwh

    def to_dict(self) -> dict[str, float | bool]:
        return {
            "stored_kwh": self.stored_kwh,
            "stored_eur": self.stored_eur,
            "unknown_kwh": self.unknown_kwh,
            "seeded": self.seeded,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Ledger:
        try:
            return cls(
                float(data["stored_kwh"]),
                float(data["stored_eur"]),
                float(data.get("unknown_kwh", 0.0)),
                bool(data.get("seeded", True)),
            )
        except AttributeError, KeyError, TypeError, ValueError:
            return cls()


def empty_result() -> dict[str, float]:
    return dict.fromkeys(RESULT_FIELDS, 0.0)


def day_summary(day: dict[str, float] | None, *, seconds: float = DAY_S) -> dict[str, Any] | None:
    """Totals of one day; ``complete`` is False when too much data was missing."""
    if day is None:
        return None
    trading = day.get("trading_eur", 0.0)
    own = day.get("self_use_eur", 0.0)
    wear = day.get("wear_eur", 0.0)
    compared = day.get("compared_s", 0.0)
    return {
        "trading_eur": round(trading, 4),
        "self_use_eur": round(own, 4),
        "wear_eur": round(wear, 4),
        "net_eur": round(trading + own - wear, 4),
        "discharged_kwh": round(day.get("discharged_kwh", 0.0), 3),
        "complete": day.get("tracked_s", 0.0) >= (1 - MISSING_SHARE) * seconds,
        "cost_with_eur": round(day["cost_with_eur"], 4) if compared > 0 else None,
        "cost_without_eur": round(day["cost_without_eur"], 4) if compared > 0 else None,
        "cost_complete": compared >= (1 - MISSING_SHARE) * seconds,
    }


def totals(days: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Add up day summaries (``days`` maps ISO date to ``day_summary`` output)."""
    out = {"trading_eur": 0.0, "self_use_eur": 0.0, "wear_eur": 0.0, "net_eur": 0.0}
    complete = bool(days)
    for summary in days.values():
        for key in out:
            out[key] += summary[key]
        complete = complete and summary["complete"]
    return {
        **{k: round(v, 2) for k, v in out.items()},
        "days": len(days),
        "complete": complete,
    }
