"""Selects for control mode and trading strategy."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .engine.settings import ControlMode, Strategy
from .entity import SmartEssEntity
from .storage.settings import SettingsValidationError


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VictronSmartEssConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([ControlModeSelect(coordinator), StrategySelect(coordinator)])


def _raise(err: SettingsValidationError) -> None:
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="invalid_settings",
        translation_placeholders={"errors": ", ".join(err.errors)},
    ) from err


class ControlModeSelect(SmartEssEntity, SelectEntity):
    _attr_options = [str(m) for m in ControlMode]

    def __init__(self, coordinator: VictronSmartEssCoordinator) -> None:
        super().__init__(coordinator, "control_mode")

    @property
    def current_option(self) -> str:
        return str(self.coordinator.settings.control_mode)

    async def async_select_option(self, option: str) -> None:
        try:
            await self.coordinator.async_set_mode(option)
        except SettingsValidationError as err:
            _raise(err)


class StrategySelect(SmartEssEntity, SelectEntity):
    _attr_options = [str(s) for s in Strategy]

    def __init__(self, coordinator: VictronSmartEssCoordinator) -> None:
        super().__init__(coordinator, "trading_strategy")

    @property
    def current_option(self) -> str:
        return str(self.coordinator.settings.strategy)

    async def async_select_option(self, option: str) -> None:
        try:
            self.coordinator.settings_manager.update({"strategy": option})
        except SettingsValidationError as err:
            _raise(err)
