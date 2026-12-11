"""Simulated ESS mode and DESS mode selects."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import DOMAIN, Sim
from .entity import SimEntity

ESS_MODES = [
    "optimized_with_battery_life",
    "optimized_no_battery_life",
    "keep_batteries_charged",
    "external_control",
]
DESS_MODES = ["off", "auto", "buy", "sell"]


async def async_setup_platform(
    hass: HomeAssistant, config: Any, add: AddEntitiesCallback, discovery_info: Any = None
) -> None:
    sim: Sim = hass.data[DOMAIN]
    add(
        [
            SimSelect(sim, "ess_mode", "ESS mode", ESS_MODES),
            SimSelect(sim, "dess_mode", "DESS mode", DESS_MODES),
        ]
    )


class SimSelect(SimEntity, SelectEntity):
    def __init__(self, sim: Sim, key: str, name: str, options: list[str]) -> None:
        super().__init__(sim, "select", key, name)
        self._key = key
        self._attr_options = options

    @property
    def current_option(self) -> str:
        return getattr(self.sim, self._key)

    async def async_select_option(self, option: str) -> None:
        setattr(self.sim, self._key, option)
        self.async_write_ha_state()
