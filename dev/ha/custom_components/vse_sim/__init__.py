"""Simulated Victron ESS installation and Zonneplan price sensor, for development only.

Never install this on a real Home Assistant: it creates fake Victron entities. The model is
simple on purpose: house load and solar follow the clock, the battery makes up the difference
between that and the grid setpoint, and the RAM setpoint override is cleared by the "GX" when
it is not refreshed within RAM_TIMEOUT_S, like a real GX does.
"""

from __future__ import annotations

import datetime as dt
import math
import random
from collections.abc import Callable
from dataclasses import dataclass, field

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

DOMAIN = "vse_sim"
PLATFORMS = (Platform.SENSOR, Platform.NUMBER, Platform.SELECT)
TICK = dt.timedelta(seconds=5)
RAM_TIMEOUT_S = 60
CAPACITY_KWH = 32.0
MAX_BATTERY_W = 15000.0
MIN_SOC, MAX_SOC = 10.0, 100.0
ABSORB_KWH = 0.4  # short last phase, to keep tests quick


@dataclass
class Sim:
    """State of the simulated installation."""

    soc: float = 45.0
    setpoint_ram: float | None = None
    setpoint_ram_at: dt.datetime | None = None
    setpoint_permanent: float = 30.0
    max_feed_in: float = 100.0
    ess_mode: str = "optimized_no_battery_life"
    dess_mode: str = "off"
    active_soc_limit: float = 20.0  # adjustable; real BatteryLife raises it by 5 % a day
    battery_life_state: str = "self_consumption_soc_above_min"
    load_w: float = 0.0
    extra_load_w: float = 0.0  # adjustable, to test use above the solar yield
    pv_w: float = 0.0
    battery_w: float = 0.0
    grid_w: float = 0.0
    # Daily solar forecast (like Forecast.Solar), adjustable to test dark and sunny days
    solar_today_kwh: float = 4.0
    solar_tomorrow_kwh: float = 18.0
    # Charge still accepted after the SoC reads 100 %, like many real batteries
    absorb_kwh: float = 0.0
    ccl_a: float = 315.0
    listeners: list[Callable[[], None]] = field(default_factory=list)

    def target_grid_w(self) -> float:
        return self.setpoint_ram if self.setpoint_ram is not None else self.setpoint_permanent

    def _battery_life(self, battery: float) -> float:
        """Block discharging at the active SoC limit, like Venus OS (simplified)."""
        life = self.ess_mode == "optimized_with_battery_life"
        ok, low, charge = (
            ("self_consumption", "soc_below_battery_life_dynamic_soc_limit", "recharge")
            if life
            else (
                "self_consumption_soc_above_min",
                "self_consumption_soc_below_min",
                "recharge_no_battery_life",
            )
        )
        limit = self.active_soc_limit
        start, stop = (limit - 10, limit - 5) if life else (limit - 5, limit)
        was_low = self.battery_life_state not in ("self_consumption", ok)
        if self.soc <= start or (self.battery_life_state == charge and self.soc < stop):
            self.battery_life_state = charge
            return 8000.0
        blocked = self.soc <= limit or (was_low and self.soc <= limit + 3)
        self.battery_life_state = low if blocked else ok
        return max(battery, 0.0) if blocked else battery

    def tick(self, now: dt.datetime, seconds: float) -> None:
        local = dt_util.as_local(now)
        hour = local.hour + local.minute / 60
        self.load_w = 450 + 250 * math.sin((hour - 7) / 24 * 2 * math.pi) + random.uniform(-80, 80)
        self.load_w += self.extra_load_w
        self.pv_w = (
            max(0.0, 2500 * math.sin((hour - 8.5) / 8 * math.pi)) if 8.5 < hour < 16.5 else 0.0
        )
        if self.setpoint_ram_at and (now - self.setpoint_ram_at).total_seconds() > RAM_TIMEOUT_S:
            self.setpoint_ram, self.setpoint_ram_at = None, None
        battery = self.target_grid_w() - self.load_w + self.pv_w  # + = charging
        battery = max(-MAX_BATTERY_W, min(MAX_BATTERY_W, battery))
        battery = self._battery_life(battery)
        if (battery > 0 and self.ccl_a <= 0) or (battery < 0 and self.soc <= MIN_SOC):
            battery = 0.0
        self.soc = max(0.0, min(100.0, self.soc + battery * seconds / 3600 / (CAPACITY_KWH * 10)))
        self.battery_w = battery
        # Last phase: at 100 % the BMS lowers the charge current limit to 0 A
        if self.soc >= MAX_SOC:
            self.absorb_kwh += max(battery, 0) * seconds / 3600 / 1000
            self.ccl_a = max(0.0, round(100 * (1 - self.absorb_kwh / ABSORB_KWH)))
        elif self.soc < 99:
            self.absorb_kwh, self.ccl_a = 0.0, 315.0
        self.grid_w = self.load_w - self.pv_w + battery
        for listener in list(self.listeners):
            listener()


def price_forecast(now: dt.datetime) -> list[dict[str, object]]:
    """Zonneplan ONE style quarter-hour forecast: today, plus tomorrow after 13:00 local."""
    local = dt_util.as_local(now)
    days = 2 if local.hour >= 13 else 1
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    items: list[dict[str, object]] = []
    for day in range(days):
        day_start = start + dt.timedelta(days=day)
        rng = random.Random(day_start.date().toordinal())
        swing, dip = rng.uniform(0.04, 0.09), rng.uniform(0.0, 0.12)
        for q in range(96):
            begin = (day_start + dt.timedelta(minutes=15 * q)).astimezone(dt.UTC)
            hour = q / 4
            epex = 0.085 + swing * math.sin((hour - 6) / 24 * 2 * math.pi)
            epex += 0.05 if 17 <= hour < 20 else 0
            epex -= dip if 2 <= hour < 4.5 else 0
            epex = round(epex + rng.uniform(-0.004, 0.004), 5)
            excl = (epex + 0.02) * 1.21
            incl = excl + 0.1108
            items.append(
                {
                    "start_date": begin.isoformat(),
                    "end_date": (begin + dt.timedelta(minutes=15)).isoformat(),
                    "price_tax_included": {"amount": round(incl * 1e7)},
                    "price_tax_excluded": {"amount": round(excl * 1e7)},
                    "sustainability_score": {"permille": 400},
                    "epex_price": epex,
                    "return_price": round((excl - 0.02) / 1.21 + 0.02, 6),
                    "bonus_active": False,
                }
            )
    return items


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    sim = Sim()
    hass.data[DOMAIN] = sim
    sim.tick(dt_util.utcnow(), 0)

    @callback
    def _tick(now: dt.datetime) -> None:
        sim.tick(now, TICK.total_seconds())

    async_track_time_interval(hass, _tick, TICK)
    for platform in PLATFORMS:
        hass.async_create_task(async_load_platform(hass, platform, DOMAIN, {}, config))
    return True
