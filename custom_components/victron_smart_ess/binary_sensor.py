"""Binary sensors: safety problem, active control, tomorrow's prices."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .engine.models import Action
from .entity import SmartEssEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VictronSmartEssConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    c = entry.runtime_data
    async_add_entities([SafetyProblem(c), ControlActive(c), TomorrowPrices(c)])


class SafetyProblem(SmartEssEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: VictronSmartEssCoordinator) -> None:
        super().__init__(coordinator, "safety_problem")

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.safety.status in ("blocked", "trading_blocked")

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        data = self.coordinator.data
        return {"issues": data.safety.codes() if data else []}


class ControlActive(SmartEssEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: VictronSmartEssCoordinator) -> None:
        super().__init__(coordinator, "control_active")

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if data is None:
            return None
        return (
            data.decision.action in (Action.CHARGE, Action.SELL)
            and not self.coordinator.settings.simulation
        )


class TomorrowPrices(SmartEssEntity, BinarySensorEntity):
    def __init__(self, coordinator: VictronSmartEssCoordinator) -> None:
        super().__init__(coordinator, "tomorrow_prices")

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if data is None or data.plan is None:
            return None
        return data.plan.tomorrow_available
