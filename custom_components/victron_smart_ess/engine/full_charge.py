"""Charge until the battery is really full ("charge until full" switch).

Pure Python. A reported SoC of 100 % does not prove that the battery is full: some
batteries still accept charge for a while. The BMS tells when it is, by lowering the
maximum allowed charge current to 0 A.

0 A alone is no proof either: a BMS also blocks charging for cold cells, high temperature
or a fault. It only counts as full at a high SoC, after the integration was charging, and
when it stays at 0 A for ``HOLD`` (no single dip).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from statistics import median

# Lowest SoC (%) at which "no charge current allowed" can mean that the battery is full.
FULL_MIN_SOC = 95.0
# How long the BMS must keep allowing no charge current.
HOLD = timedelta(seconds=120)
# Quarters planned for the last phase, in which the SoC already reads 100 %, until a few
# full charges have been measured.
TAPER_QUARTERS = 4
# The SoC from which the last phase is measured.
TOP_SOC = 99.5
# Measured last phases kept, and the bounds for the quarters planned from them.
TAPER_KEEP = 5
TAPER_MIN_QUARTERS = 1
TAPER_MAX_QUARTERS = 8


def taper_quarters(minutes: Sequence[float]) -> int:
    """Quarters to plan for the last phase, from the measured durations (minutes).

    The median of the most recent measurements, rounded up to whole quarters, so a single
    unusual charge does not move the plan. Without measurements: ``TAPER_QUARTERS``.
    """
    recent = [m for m in minutes[-TAPER_KEEP:] if m >= 0]
    if not recent:
        return TAPER_QUARTERS
    quarters = math.ceil(median(recent) / 15)
    return min(max(quarters, TAPER_MIN_QUARTERS), TAPER_MAX_QUARTERS)


def remember_taper(minutes: Sequence[float], measured: float) -> list[float]:
    """Add a measured last phase, keeping only the most recent ``TAPER_KEEP``."""
    return [*minutes, round(measured, 1)][-TAPER_KEEP:]


class FullChargeStatus(StrEnum):
    OFF = "off"  # switch off
    NO_SENSOR = "no_sensor"  # switch on, but no charge current limit configured
    UNAVAILABLE = "unavailable"  # limit unknown or stale: the normal SoC limit applies
    ACTIVE = "active"  # charge quarters continue until the battery is full
    BMS_BLOCKED = "bms_blocked"  # the BMS allows no charging, but the battery is not full
    FULL = "full"  # done: the switch must be turned off

    @property
    def replaces_soc_limit(self) -> bool:
        return self in (
            FullChargeStatus.ACTIVE,
            FullChargeStatus.BMS_BLOCKED,
            FullChargeStatus.FULL,
        )


@dataclass(frozen=True, slots=True)
class FullChargeState:
    status: FullChargeStatus
    zero_since: datetime | None = None  # carried over to the next evaluation


def evaluate_full_charge(
    *,
    enabled: bool,
    soc: float | None,
    current_limits: Sequence[float | None],
    charging: bool,
    zero_since: datetime | None,
    now: datetime,
) -> FullChargeState:
    """Judge the maximum allowed charge current of every battery.

    ``current_limits`` holds one value per configured sensor, None when unknown or stale.
    ``soc`` is the lowest known SoC. ``charging`` tells whether the integration was charging
    until now; the 0 A period only starts then, so switching on with a resting battery does
    not end at once.
    """
    if not enabled:
        return FullChargeState(FullChargeStatus.OFF)
    if not current_limits:
        return FullChargeState(FullChargeStatus.NO_SENSOR)
    known = [limit for limit in current_limits if limit is not None]
    if len(known) < len(current_limits) or soc is None:
        return FullChargeState(FullChargeStatus.UNAVAILABLE)
    if any(limit > 0 for limit in known):
        return FullChargeState(FullChargeStatus.ACTIVE)
    if zero_since is None:
        return FullChargeState(FullChargeStatus.ACTIVE, now if charging else None)
    if now - zero_since < HOLD:
        return FullChargeState(FullChargeStatus.ACTIVE, zero_since)
    status = FullChargeStatus.FULL if soc >= FULL_MIN_SOC else FullChargeStatus.BMS_BLOCKED
    return FullChargeState(status, zero_since)
