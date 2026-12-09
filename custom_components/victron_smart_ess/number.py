"""Number entities for trading settings (all validated by the SettingsManager)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .entity import SmartEssEntity
from .storage.settings import SettingsValidationError

PRICE_UNIT = "EUR/kWh"


@dataclass(frozen=True, kw_only=True)
class SmartEssNumberDescription(NumberEntityDescription):
    setting: str
    scale: float = 1.0  # displayed = stored * scale
    integer: bool = False


NUMBERS: tuple[SmartEssNumberDescription, ...] = (
    SmartEssNumberDescription(
        key="charge_quarters",
        setting="charge_quarters",
        native_min_value=0,
        native_max_value=96,
        native_step=1,
        integer=True,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="sell_quarters",
        setting="sell_quarters",
        native_min_value=0,
        native_max_value=96,
        native_step=1,
        integer=True,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="absolute_charge_price",
        setting="absolute_charge_price",
        native_min_value=-1,
        native_max_value=1,
        native_step=0.001,
        native_unit_of_measurement=PRICE_UNIT,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="minimum_margin",
        setting="min_margin",
        native_min_value=0,
        native_max_value=1,
        native_step=0.001,
        native_unit_of_measurement=PRICE_UNIT,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="round_trip_efficiency",
        setting="round_trip_efficiency",
        scale=100,
        native_min_value=50,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="battery_wear_cost",
        setting="battery_wear_cost",
        native_min_value=0,
        native_max_value=0.5,
        native_step=0.001,
        native_unit_of_measurement=PRICE_UNIT,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="maximum_soc",
        setting="max_charge_soc",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
    ),
    SmartEssNumberDescription(
        key="restart_charge_soc",
        setting="restart_charge_soc",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
    ),
    SmartEssNumberDescription(
        key="minimum_discharge_soc",
        setting="min_sell_soc",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
    ),
    SmartEssNumberDescription(
        key="restart_sell_soc",
        setting="restart_sell_soc",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
    ),
    SmartEssNumberDescription(
        key="charge_power",
        setting="charge_power_w",
        integer=True,
        native_min_value=0,
        native_max_value=50000,
        native_step=100,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=NumberDeviceClass.POWER,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="discharge_power",
        setting="sell_power_w",
        integer=True,
        native_min_value=0,
        native_max_value=50000,
        native_step=100,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=NumberDeviceClass.POWER,
        mode=NumberMode.BOX,
    ),
    SmartEssNumberDescription(
        key="normal_setpoint",
        setting="normal_setpoint_w",
        integer=True,
        native_min_value=-10000,
        native_max_value=10000,
        native_step=10,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=NumberDeviceClass.POWER,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VictronSmartEssConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(SmartEssNumber(coordinator, d) for d in NUMBERS)


class SmartEssNumber(SmartEssEntity, NumberEntity):
    entity_description: SmartEssNumberDescription

    def __init__(
        self, coordinator: VictronSmartEssCoordinator, description: SmartEssNumberDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float:
        value = getattr(self.coordinator.settings, self.entity_description.setting)
        return round(value * self.entity_description.scale, 6)

    async def async_set_native_value(self, value: float) -> None:
        d = self.entity_description
        stored: float | int = value / d.scale
        if d.integer:
            stored = round(stored)
        try:
            self.coordinator.settings_manager.update({d.setting: stored})
        except SettingsValidationError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_settings",
                translation_placeholders={"errors": ", ".join(err.errors)},
            ) from err
