"""Base entity for the simulator."""

from __future__ import annotations

from homeassistant.helpers.entity import Entity

from . import DOMAIN, Sim


class SimEntity(Entity):
    _attr_should_poll = False

    def __init__(self, sim: Sim, platform: str, key: str, name: str) -> None:
        self.sim = sim
        self._attr_name = f"GX sim {name}"
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self.entity_id = f"{platform}.gx_sim_{key}"

    async def async_added_to_hass(self) -> None:
        self.sim.listeners.append(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        self.sim.listeners.remove(self.async_write_ha_state)
