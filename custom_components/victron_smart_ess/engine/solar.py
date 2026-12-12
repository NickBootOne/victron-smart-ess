"""Daily grid charge target from the expected solar yield.

Pure Python. On a dark day the battery is charged from the grid up to ``max_charge_soc``;
on a sunny day grid charging stops earlier, so the expected solar surplus has room:

    surplus = max(expected_solar_kwh - solar_daytime_use_kwh, 0)
    target  = max_charge_soc - surplus / capacity * 100, never below solar_min_charge_soc

An unknown forecast is never treated as "no sun" or "lots of sun": the target then stays
at ``max_charge_soc`` (today's behaviour) and the reason says why.
"""

from __future__ import annotations

from dataclasses import dataclass

from .settings import InstallationLimits, Settings


@dataclass(frozen=True, slots=True)
class ChargeTarget:
    soc: float  # grid charge target for the day (%)
    reason: str  # little_sun, sun_expected, solar_unknown
    expected_kwh: float | None = None
    surplus_kwh: float | None = None

    @property
    def lowered(self) -> bool:
        return self.reason == "sun_expected"


def charge_target(
    expected_kwh: float | None, settings: Settings, limits: InstallationLimits
) -> ChargeTarget:
    maximum = settings.max_charge_soc
    if expected_kwh is None or limits.battery_capacity_kwh <= 0:
        return ChargeTarget(maximum, "solar_unknown", expected_kwh)
    surplus = max(expected_kwh - settings.solar_daytime_use_kwh, 0.0)
    room = surplus / limits.battery_capacity_kwh * 100
    floor = min(settings.solar_min_charge_soc, maximum)
    target = round(max(maximum - room, floor), 1)
    if target >= maximum:
        return ChargeTarget(maximum, "little_sun", expected_kwh, round(surplus, 2))
    return ChargeTarget(target, "sun_expected", expected_kwh, round(surplus, 2))
