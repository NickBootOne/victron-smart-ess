"""Buttons: recalculate, reset settings, clear manual overrides, reset learned use."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .entity import SmartEssEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VictronSmartEssConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            SmartEssButton(coordinator, "recalculate"),
            SmartEssButton(coordinator, "reset_settings"),
            SmartEssButton(coordinator, "clear_overrides"),
            SmartEssButton(coordinator, "reset_consumption"),
        ]
    )


class SmartEssButton(SmartEssEntity, ButtonEntity):
    def __init__(self, coordinator: VictronSmartEssCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._key = key
        if key != "recalculate":
            self._attr_entity_category = EntityCategory.CONFIG

    async def async_press(self) -> None:
        if self._key == "reset_settings":
            self.coordinator.settings_manager.reset_defaults()
        elif self._key == "clear_overrides":
            self.coordinator.settings_manager.clear_overrides()
        elif self._key == "reset_consumption":
            self.coordinator.consumption.reset()
        await self.coordinator.async_request_refresh()
