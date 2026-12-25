"""Simulated writable Victron numbers: grid setpoints and the feed-in limit."""

from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DOMAIN, Sim
from .entity import SimEntity


async def async_setup_platform(
    hass: HomeAssistant, config: Any, add: AddEntitiesCallback, discovery_info: Any = None
) -> None:
    sim: Sim = hass.data[DOMAIN]
    add(
        [
            SetpointRam(sim),
            SetpointPermanent(sim),
            MaxFeedIn(sim),
            SolarForecastInput(sim, "today"),
            SolarForecastInput(sim, "tomorrow"),
            SocInput(sim),
            ActiveSocLimit(sim),
            ExtraLoad(sim),
        ]
    )


class SimNumber(SimEntity, NumberEntity):
    _attr_native_unit_of_measurement = "W"
    _attr_device_class = NumberDeviceClass.POWER
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = -30000
    _attr_native_max_value = 30000
    _attr_native_step = 1


class SetpointRam(SimNumber):
    """Like /Overrides/Setpoint: unknown when the GX cleared it."""

    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "number", "grid_setpoint_ram", "Grid setpoint (RAM override)")

    @property
    def native_value(self) -> float | None:
        return self.sim.setpoint_ram

    async def async_set_native_value(self, value: float) -> None:
        self.sim.setpoint_ram, self.sim.setpoint_ram_at = value, dt_util.utcnow()
        self.async_write_ha_state()


class SetpointPermanent(SimNumber):
    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "number", "grid_setpoint", "Grid setpoint (permanent)")

    @property
    def native_value(self) -> float:
        return self.sim.setpoint_permanent

    async def async_set_native_value(self, value: float) -> None:
        self.sim.setpoint_permanent = value
        self.async_write_ha_state()


class ExtraLoad(SimNumber):
    """Extra house load on top of the daily curve."""

    _attr_native_min_value = 0

    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "number", "extra_load", "Extra house load")

    @property
    def native_value(self) -> float:
        return self.sim.extra_load_w

    async def async_set_native_value(self, value: float) -> None:
        self.sim.extra_load_w = value
        self.async_write_ha_state()


class MaxFeedIn(SimNumber):
    _attr_native_min_value = -1

    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "number", "max_feed_in", "Maximum feed-in")

    @property
    def native_value(self) -> float:
        return self.sim.max_feed_in

    async def async_set_native_value(self, value: float) -> None:
        self.sim.max_feed_in = value
        self.async_write_ha_state()


class SolarForecastInput(SimEntity, NumberEntity):
    """Set the simulated solar forecast to test dark and sunny days."""

    _attr_native_unit_of_measurement = "kWh"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 0.5

    def __init__(self, sim: Sim, day: str) -> None:
        super().__init__(sim, "number", f"solar_{day}", f"Set solar forecast {day}")
        self._attr = f"solar_{day}_kwh"

    @property
    def native_value(self) -> float:
        return getattr(self.sim, self._attr)

    async def async_set_native_value(self, value: float) -> None:
        setattr(self.sim, self._attr, value)
        self.async_write_ha_state()


class SocInput(SimEntity, NumberEntity):
    """Set the simulated SoC, for example to test the last phase of charging."""

    _attr_native_unit_of_measurement = "%"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 0.1

    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "number", "soc", "Set battery SoC")

    @property
    def native_value(self) -> float:
        return round(self.sim.soc, 1)

    async def async_set_native_value(self, value: float) -> None:
        self.sim.soc = value
        self.async_write_ha_state()


class ActiveSocLimit(SocInput):
    """Set Victron's active minimum SoC, to test BatteryLife."""

    def __init__(self, sim: Sim) -> None:
        SimEntity.__init__(self, sim, "number", "active_soc_limit", "Active SoC limit")

    @property
    def native_value(self) -> float:
        return self.sim.active_soc_limit

    async def async_set_native_value(self, value: float) -> None:
        self.sim.active_soc_limit = value
        self.async_write_ha_state()
