"""Charge until the battery is really full ("charge until full" switch).

Pure Python. A reported SoC of 100 % does not prove that the battery is full: some
batteries still accept charge for a while. The BMS tells when it is, by lowering the
maximum allowed charge current to 0 A.

0 A alone is no proof either: a BMS also blocks charging for cold cells, high temperature
or a fault. It only counts as full at a high SoC, after the integration was charging, and
when it stays at 0 A for ``HOLD`` (no single dip).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

# Lowest SoC (%) at which "no charge current allowed" can mean that the battery is full.
FULL_MIN_SOC = 95.0
# How long the BMS must keep allowing no charge current.
HOLD = timedelta(seconds=120)
# Quarters planned for the last phase, in which the SoC already reads 100 %.
TAPER_QUARTERS = 4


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
