"""Shared test helpers for engine tests (no Home Assistant needed)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from custom_components.victron_smart_ess.engine.models import PriceSlot
from custom_components.victron_smart_ess.engine.settings import InstallationLimits, Settings

AMS = ZoneInfo("Europe/Amsterdam")


def day_slots(
    day: date,
    buy: list[float] | None = None,
    sell: list[float] | None = None,
    tz: ZoneInfo = AMS,
    minutes: int = 15,
) -> list[PriceSlot]:
    """Create consecutive slots for a local calendar day (handles DST via UTC math)."""
    start = datetime.combine(day, time.min, tz)
    end = datetime.combine(day + timedelta(days=1), time.min, tz)
    utc = ZoneInfo("UTC")
    count = int((end.astimezone(utc) - start.astimezone(utc)).total_seconds() // (minutes * 60))
    buy = buy if buy is not None else [0.25] * count
    sell = sell if sell is not None else buy
    slots = []
    cursor = start.astimezone(ZoneInfo("UTC"))
    for i in range(count):
        stop = cursor + timedelta(minutes=minutes)
        slots.append(PriceSlot(cursor, stop, buy[i % len(buy)], sell[i % len(sell)]))
        cursor = stop
    return slots


def limits(**kw: float) -> InstallationLimits:
    base = {
        "battery_capacity_kwh": 32.0,
        "max_charge_power_w": 15000,
        "max_discharge_power_w": 15000,
        "max_grid_import_w": 17000,
        "max_grid_export_w": 17000,
        "confirmed": True,
    }
    base.update(kw)
    return InstallationLimits(**base)  # type: ignore[arg-type]


def settings(**kw: object) -> Settings:
    s = Settings()
    for key, value in kw.items():
        setattr(s, key, value)
    return s
