"""Base entity for Victron Smart ESS."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME, VERSION
from .coordinator import VictronSmartEssCoordinator


class SmartEssEntity(CoordinatorEntity[VictronSmartEssCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: VictronSmartEssCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title or NAME,
            manufacturer="Victron Smart ESS",
            model="Energy management controller",
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.settings_manager.add_listener(self.async_write_ha_state)
        )
