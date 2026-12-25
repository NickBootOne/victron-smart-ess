"""Simulated measurements and a Zonneplan ONE style price sensor."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DOMAIN, Sim, price_forecast
from .entity import SimEntity

MEASUREMENTS = (
    ("battery_soc", "Battery SOC", "%", SensorDeviceClass.BATTERY, lambda s: round(s.soc, 1)),
    ("battery_power", "Battery power", "W", SensorDeviceClass.POWER, lambda s: round(s.battery_w)),
    ("grid_power", "Grid power", "W", SensorDeviceClass.POWER, lambda s: round(s.grid_w)),
    ("pv_power", "PV power", "W", SensorDeviceClass.POWER, lambda s: round(s.pv_w)),
    ("battery_voltage", "Battery voltage", "V", SensorDeviceClass.VOLTAGE, lambda s: 52.4),
    (
        "battery_temperature",
        "Battery temperature",
        "°C",
        SensorDeviceClass.TEMPERATURE,
        lambda s: 18.5,
    ),
    (
        "charge_current_limit",
        "Charge current limit",
        "A",
        SensorDeviceClass.CURRENT,
        lambda s: s.ccl_a,
    ),
    (
        "discharge_current_limit",
        "Discharge current limit",
        "A",
        SensorDeviceClass.CURRENT,
        lambda s: 315,
    ),
)


async def async_setup_platform(
    hass: HomeAssistant, config: Any, add: AddEntitiesCallback, discovery_info: Any = None
) -> None:
    sim: Sim = hass.data[DOMAIN]
    entities: list[SensorEntity] = [Measurement(sim, m) for m in MEASUREMENTS]
    entities += [PriceSensor(sim), BatteryLifeState(sim)]
    entities += [SolarForecast(sim, "today"), SolarForecast(sim, "tomorrow")]
    add(entities)


class Measurement(SimEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, sim: Sim, spec: tuple[Any, ...]) -> None:
        key, name, unit, device_class, value = spec
        super().__init__(sim, "sensor", key, name)
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._value = value

    @property
    def native_value(self) -> float:
        return self._value(self.sim)


class BatteryLifeState(SimEntity, SensorEntity):
    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "sensor", "batterylife_state", "ESS BatteryLife state")

    @property
    def native_value(self) -> str:
        return self.sim.battery_life_state


class SolarForecast(SimEntity, SensorEntity):
    """Daily solar forecast in kWh, like Forecast.Solar's energy production sensors."""

    _attr_native_unit_of_measurement = "kWh"
    _attr_device_class = SensorDeviceClass.ENERGY

    def __init__(self, sim: Sim, day: str) -> None:
        super().__init__(sim, "sensor", f"energy_production_{day}", f"Solar forecast {day}")
        self._day = day

    @property
    def native_value(self) -> float:
        return getattr(self.sim, f"solar_{self._day}_kwh")


class PriceSensor(SimEntity, SensorEntity):
    """Mimics the Zonneplan ONE quarter-hour tariff sensor (amounts scaled by 1e7)."""

    _attr_native_unit_of_measurement = "€/kWh"

    def __init__(self, sim: Sim) -> None:
        super().__init__(sim, "sensor", "price", "Zonneplan-style tariff")
        self.entity_id = "sensor.sim_zonneplan_current_quarter_hourly_electricity_tariff"
        self._forecast: list[dict[str, Any]] = []

    @property
    def native_value(self) -> float | None:
        self._forecast = price_forecast(dt_util.utcnow())
        now = dt_util.utcnow().isoformat()
        current = [i for i in self._forecast if i["start_date"] <= now < i["end_date"]]
        return round(current[0]["price_tax_included"]["amount"] / 1e7, 4) if current else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"forecast": self._forecast}
