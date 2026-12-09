"""Sensors exposing decisions, prices and the plan."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .engine.models import Action
from .entity import SmartEssEntity

PRICE_UNIT = "EUR/kWh"


@dataclass(frozen=True, kw_only=True)
class SmartEssSensorDescription(SensorEntityDescription):
    value: Callable[[VictronSmartEssCoordinator], Any]
    attrs: Callable[[VictronSmartEssCoordinator], dict[str, Any]] | None = None


def _data(c: VictronSmartEssCoordinator) -> Any:
    return c.data


def _next(c: VictronSmartEssCoordinator, action: Action) -> datetime | None:
    if c.data is None or c.data.plan is None:
        return None
    slot = c.data.plan.next_action(c.data.now, action)
    return slot.start if slot else None


def _today_margin(c: VictronSmartEssCoordinator) -> float | None:
    if c.data is None or c.data.plan is None or not c.data.plan.days:
        return None
    return c.data.plan.days[0].expected_margin_eur


def _plan_attrs(c: VictronSmartEssCoordinator) -> dict[str, Any]:
    if c.data is None or c.data.plan is None:
        return {}
    plan = c.data.plan
    compact = [
        {"start": s.start.isoformat(), "action": str(s.action), "buy": s.buy, "sell": s.sell}
        for s in plan.slots
        if s.action is not Action.IDLE
    ]
    return {
        "tomorrow_available": plan.tomorrow_available,
        "planned_actions": compact,
        "days": [d.as_dict() for d in plan.days],
    }


SENSORS: tuple[SmartEssSensorDescription, ...] = (
    SmartEssSensorDescription(
        key="current_action",
        device_class=SensorDeviceClass.ENUM,
        options=["charge", "sell", "idle", "none"],
        value=lambda c: str(c.data.decision.action) if c.data else None,
        attrs=lambda c: {
            "reason": c.data.decision.reason if c.data else None,
            "controller": c.data.decision.controller if c.data else None,
            "simulation": c.settings.simulation,
            "control_mode": str(c.settings.control_mode),
            "blocked": c.data.decision.blocked if c.data else [],
        },
    ),
    SmartEssSensorDescription(
        key="decision_reason",
        value=lambda c: c.data.decision.reason if c.data else None,
    ),
    SmartEssSensorDescription(
        key="controller",
        device_class=SensorDeviceClass.ENUM,
        options=["victron_smart_ess", "victron_ess", "manual", "dess"],
        value=lambda c: c.data.decision.controller if c.data else None,
    ),
    SmartEssSensorDescription(
        key="current_buy_price",
        native_unit_of_measurement=PRICE_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value=lambda c: c.data.prices.get("current_buy") if c.data else None,
        attrs=lambda c: {"basis": c.data.prices.get("buy_basis")} if c.data else {},
    ),
    SmartEssSensorDescription(
        key="current_sell_price",
        native_unit_of_measurement=PRICE_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value=lambda c: c.data.prices.get("current_sell") if c.data else None,
        attrs=lambda c: {"basis": c.data.prices.get("sell_basis")} if c.data else {},
    ),
    SmartEssSensorDescription(
        key="next_charge",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda c: _next(c, Action.CHARGE),
    ),
    SmartEssSensorDescription(
        key="next_sell",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda c: _next(c, Action.SELL),
    ),
    SmartEssSensorDescription(
        key="expected_margin",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        value=_today_margin,
    ),
    SmartEssSensorDescription(
        key="target_grid_setpoint",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda c: c.data.decision.setpoint_w if c.data else None,
        attrs=lambda c: {
            "written_w": c.actuator.state.written_w,
            "simulation": c.settings.simulation,
        },
    ),
    SmartEssSensorDescription(
        key="planning",
        value=lambda c: (
            sum(1 for s in c.data.plan.slots if s.action is not Action.IDLE and not s.past)
            if c.data and c.data.plan
            else None
        ),
        attrs=_plan_attrs,
    ),
    SmartEssSensorDescription(
        key="safety_status",
        device_class=SensorDeviceClass.ENUM,
        options=["ok", "warning", "trading_blocked", "blocked"],
        value=lambda c: c.data.safety.status if c.data else None,
        attrs=lambda c: {"issues": c.data.safety.codes()} if c.data else {},
    ),
    SmartEssSensorDescription(
        key="available_energy",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda c: c.data.readings.get("available_kwh") if c.data else None,
    ),
    SmartEssSensorDescription(
        key="price_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda c: ("ok" if not c.data.prices.get("errors") else "error") if c.data else None,
        attrs=lambda c: (
            {
                "errors": c.data.prices.get("errors"),
                "warnings": c.data.prices.get("warnings"),
                "provider": c.provider,
                "intervals": c.data.prices.get("count"),
            }
            if c.data
            else {}
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VictronSmartEssConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(SmartEssSensor(coordinator, d) for d in SENSORS)


class SmartEssSensor(SmartEssEntity, SensorEntity):
    entity_description: SmartEssSensorDescription
    _unrecorded_attributes = frozenset({"planned_actions", "days", "issues", "errors", "warnings"})

    def __init__(
        self, coordinator: VictronSmartEssCoordinator, description: SmartEssSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs is None:
            return None
        return self.entity_description.attrs(self.coordinator)
