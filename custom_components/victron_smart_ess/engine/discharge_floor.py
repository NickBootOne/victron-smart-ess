"""Victron's own minimum SoC, including BatteryLife (issue #43).

Pure Python. Venus OS blocks discharging at the "active SoC limit" and can charge from the
grid by itself. With BatteryLife that limit rises by 5 % a day while the battery does not
get full enough, so it can be far above the minimum SoC the user has set. The integration
only reads this: it never changes the ESS mode, the minimum SoC or BatteryLife.

Behaviour verified against Victron's ``dbus-systemcalc-py`` (``delegates/batterylife.py``).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from .settings import Settings

# Discharging is allowed again when the SoC is above the limit plus this (SocSwitchOffset).
RESUME_ABOVE_LIMIT = 3.0


class FloorStatus(StrEnum):
    UNKNOWN = "unknown"  # not configured, unavailable or a state we do not know
    OK = "ok"
    BLOCKED = "blocked"
    SLOW_CHARGE = "slow_charge"  # blocked, and charging slowly from the grid
    RECHARGE = "recharge"  # blocked, and charging from the grid


# State of the Victron GX integration -> (status, caused by BatteryLife)
STATES: dict[str, tuple[FloorStatus, bool]] = {
    "disabled": (FloorStatus.OK, False),
    "with_battery_life": (FloorStatus.OK, True),
    "self_consumption": (FloorStatus.OK, True),
    "self_consumption_soc_exceeds_85": (FloorStatus.OK, True),
    "self_consumption_soc_at_100": (FloorStatus.OK, True),
    "soc_below_battery_life_dynamic_soc_limit": (FloorStatus.BLOCKED, True),
    "sustain": (FloorStatus.BLOCKED, True),
    "soc_below_soc_limit_24_hours": (FloorStatus.SLOW_CHARGE, True),
    "recharge": (FloorStatus.RECHARGE, True),
    "self_consumption_soc_above_min": (FloorStatus.OK, False),
    "self_consumption_soc_below_min": (FloorStatus.BLOCKED, False),
    "recharge_no_battery_life": (FloorStatus.RECHARGE, False),
}


@dataclass(frozen=True, slots=True)
class DischargeFloor:
    status: FloorStatus = FloorStatus.UNKNOWN
    battery_life: bool = False
    limit_soc: float | None = None  # active SoC limit now

    @property
    def blocked(self) -> bool:
        return self.status not in (FloorStatus.UNKNOWN, FloorStatus.OK)

    @property
    def resume_soc(self) -> float | None:
        """SoC above which a blocked battery may discharge again."""
        return None if self.limit_soc is None else min(self.limit_soc + RESUME_ABOVE_LIMIT, 100.0)

    @property
    def floor_soc(self) -> float | None:
        """SoC below which the battery supplies nothing now; None = unknown."""
        return self.resume_soc if self.blocked else self.limit_soc

    def as_dict(self) -> dict[str, object]:
        return {
            "status": str(self.status),
            "blocked": self.blocked,
            "battery_life": self.battery_life,
            "limit_soc": self.limit_soc,
            "resume_soc": self.resume_soc,
        }


def evaluate_floor(state: str | None, limit_soc: float | None) -> DischargeFloor:
    """Combine the BatteryLife state and the active SoC limit; either may be unknown."""
    status, battery_life = STATES.get(state or "", (FloorStatus.UNKNOWN, False))
    if limit_soc is not None and not 0 <= limit_soc <= 100:
        limit_soc = None
    return DischargeFloor(status, battery_life, limit_soc)


def with_floor(settings: Settings, floor: DischargeFloor) -> Settings:
    """Settings whose discharge limits are at least the floor Victron applies anyway.

    Only ever raises the limits: planning and selling below a level at which Victron
    refuses to discharge would promise energy that is not available.
    """
    soc = floor.floor_soc
    if soc is None or soc <= min(settings.battery_floor_soc, settings.min_sell_soc):
        return settings
    return replace(
        settings,
        battery_floor_soc=max(settings.battery_floor_soc, soc),
        min_sell_soc=max(settings.min_sell_soc, soc),
        restart_sell_soc=max(settings.restart_sell_soc, soc),
    )
