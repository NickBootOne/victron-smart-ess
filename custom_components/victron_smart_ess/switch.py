"""Switches for trading permissions and simulation mode."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .entity import SmartEssEntity
from .storage.settings import SettingsValidationError

SWITCHES = {
    "market_trading": "market_trading",
    "auto_sell": "auto_sell",
    "auto_charge": "auto_charge",
    "simulation": "simulation",
    "solar_charging": "solar_charging",
    "charge_until_full": "charge_until_full",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VictronSmartEssConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        SmartEssSwitch(coordinator, key, setting) for key, setting in SWITCHES.items()
    )


class SmartEssSwitch(SmartEssEntity, SwitchEntity):
    def __init__(self, coordinator: VictronSmartEssCoordinator, key: str, setting: str) -> None:
        super().__init__(coordinator, key)
        self._setting = setting

    @property
    def available(self) -> bool:
        if self._setting == "charge_until_full" and not self.coordinator.charge_limit_configured:
            return False  # without the BMS limit nobody knows when the battery is full
        return super().available

    @property
    def is_on(self) -> bool:
        return bool(getattr(self.coordinator.settings, self._setting))

    async def _set(self, value: bool) -> None:
        try:
            self.coordinator.settings_manager.update({self._setting: value})
        except SettingsValidationError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_settings",
                translation_placeholders={"errors": ", ".join(err.errors)},
            ) from err

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)
