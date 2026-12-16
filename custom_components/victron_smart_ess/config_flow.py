"""Config flow and options flow.

Steps: price provider -> (provider options) -> Victron control entities -> measurements ->
installation limits -> review. The review step shows every selected entity with its
current value, availability and validation result before anything is saved.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector as sel
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CONTROL_METHOD,
    CONF_ENTITIES,
    CONF_GX_DEVICE,
    CONF_LIMITS,
    CONF_PRICE_ENTITY,
    CONF_PROVIDER,
    CONF_PROVIDER_OPTIONS,
    CONF_SELL_PRICE_ENTITY,
    CONFIG_MINOR_VERSION,
    CONFIG_VERSION,
    CONTROL_PERMANENT,
    CONTROL_TEMPORARY,
    DOMAIN,
    NAME,
)
from .detection import detect_price_entity, detect_victron
from .providers import PROVIDER_EPEX, PROVIDER_GENERIC, PROVIDER_ZONNEPLAN, parse_prices
from .victron.catalog import ROLE_BY_KEY, validate_unit, writable_conflicts

CONTROL_ROLES = (
    "battery_soc",
    "grid_setpoint_temporary",
    "grid_setpoint_permanent",
    "dess_mode",
    "ess_mode",
    "max_feed_in",
    "max_discharge",
)
MEASUREMENT_ROLES = (
    "battery_power",
    "grid_power",
    "pv_power",
    "solar_forecast_today",
    "solar_forecast_tomorrow",
    "ev_charger_power",
    "grid_import_energy",
    "grid_export_energy",
    "battery_soc_individual",
    "charge_current_limit",
    "discharge_current_limit",
    "battery_voltage",
    "battery_temperature",
)
LIMIT_KEYS = (
    "battery_capacity_kwh",
    "max_charge_power_w",
    "max_discharge_power_w",
    "max_grid_import_w",
    "max_grid_export_w",
)
UNAVAILABLE = ("unavailable", "unknown")


def _entity_selector(role_key: str) -> sel.EntitySelector:
    role = ROLE_BY_KEY[role_key]
    return sel.EntitySelector(
        sel.EntitySelectorConfig(domain=list(role.domains), multiple=role.multiple)
    )


def _number(minimum: float, maximum: float, step: float, unit: str) -> sel.NumberSelector:
    return sel.NumberSelector(
        sel.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            unit_of_measurement=unit,
            mode=sel.NumberSelectorMode.BOX,
        )
    )


def validate_roles(
    hass: HomeAssistant, entities: dict[str, Any], keys: tuple[str, ...]
) -> dict[str, str]:
    """Return {field: error_key} for wrong domains/units and conflicting writable entities."""
    errors: dict[str, str] = {}
    for key in keys:
        value = entities.get(key)
        if not value:
            continue
        role = ROLE_BY_KEY[key]
        for entity_id in value if isinstance(value, list) else [value]:
            if entity_id.split(".", 1)[0] not in role.domains:
                errors[key] = "wrong_domain"
                break
            state = hass.states.get(entity_id)
            if state is not None and not validate_unit(
                role, state.attributes.get("unit_of_measurement")
            ):
                errors[key] = "wrong_unit"
                break
    for key in writable_conflicts(entities):
        errors[key] = "writable_conflict"
    return errors


def review_markdown(hass: HomeAssistant, data: dict[str, Any]) -> str:
    """Markdown table of all selected entities with value, availability and status."""
    entities: dict[str, Any] = data.get(CONF_ENTITIES, {})
    method = data.get(CONF_CONTROL_METHOD, CONTROL_TEMPORARY)
    lines = ["| | Role | Entity | Value | Status |", "|---|---|---|---|---|"]
    rows: list[tuple[str, str]] = [("price_entity", data.get(CONF_PRICE_ENTITY, ""))]
    if data.get(CONF_SELL_PRICE_ENTITY):
        rows.append(("sell_price_entity", data[CONF_SELL_PRICE_ENTITY]))
    for key in CONTROL_ROLES + MEASUREMENT_ROLES:
        value = entities.get(key)
        if isinstance(value, list):
            rows.extend((key, v) for v in value)
        else:
            rows.append((key, value or ""))
    for key, entity_id in rows:
        role = ROLE_BY_KEY.get(key)
        required = (
            key in ("price_entity", "battery_soc")
            or (key == "grid_setpoint_temporary" and method == CONTROL_TEMPORARY)
            or (key == "grid_setpoint_permanent" and method == CONTROL_PERMANENT)
        )
        if not entity_id:
            icon = "⛔" if required else "➖"
            status = "required, missing" if required else "not configured (feature disabled)"
            lines.append(f"| {icon} | {key} | – | – | {status} |")
            continue
        state = hass.states.get(entity_id)
        if state is None:
            lines.append(f"| ⛔ | {key} | `{entity_id}` | – | entity not found |")
            continue
        unit = state.attributes.get("unit_of_measurement") or ""
        value_text = f"{state.state} {unit}".strip()
        if len(value_text) > 24:
            value_text = value_text[:21] + "..."
        if state.state in UNAVAILABLE and key != "grid_setpoint_temporary":
            icon, status = "⚠️", "unavailable now"
        elif role is not None and not validate_unit(
            role, state.attributes.get("unit_of_measurement")
        ):
            icon, status = "⚠️", f"unexpected unit (expected {', '.join(role.units)})"
        else:
            icon, status = "✅", "ok" + (" (writable)" if role and role.writable else "")
        lines.append(f"| {icon} | {key} | `{entity_id}` | {value_text} | {status} |")
    return "\n".join(lines)


class _FlowLogic:
    """Shared step logic for the config flow and the options flow."""

    hass: HomeAssistant
    data: dict[str, Any]

    def _price_schema(self, include_name: bool) -> vol.Schema:
        provider, entity_id = detect_price_entity(self.hass)
        defaults = {
            CONF_PROVIDER: self.data.get(CONF_PROVIDER, provider or PROVIDER_ZONNEPLAN),
            CONF_PRICE_ENTITY: self.data.get(CONF_PRICE_ENTITY, entity_id),
        }
        fields: dict[Any, Any] = {}
        if include_name:
            fields[vol.Required("name", default=NAME)] = str
        fields[vol.Required(CONF_PROVIDER, default=defaults[CONF_PROVIDER])] = sel.SelectSelector(
            sel.SelectSelectorConfig(
                options=[PROVIDER_ZONNEPLAN, PROVIDER_EPEX, PROVIDER_GENERIC],
                translation_key="provider",
                mode=sel.SelectSelectorMode.LIST,
            )
        )
        price_key = (
            vol.Required(CONF_PRICE_ENTITY, default=defaults[CONF_PRICE_ENTITY])
            if defaults[CONF_PRICE_ENTITY]
            else vol.Required(CONF_PRICE_ENTITY)
        )
        fields[price_key] = sel.EntitySelector(sel.EntitySelectorConfig(domain="sensor"))
        fields[
            vol.Optional(
                CONF_SELL_PRICE_ENTITY,
                description={"suggested_value": self.data.get(CONF_SELL_PRICE_ENTITY)},
            )
        ] = sel.EntitySelector(sel.EntitySelectorConfig(domain="sensor"))
        return vol.Schema(fields)

    def _validate_price(self, user_input: dict[str, Any]) -> dict[str, str]:
        state = self.hass.states.get(user_input[CONF_PRICE_ENTITY])
        if state is None:
            return {CONF_PRICE_ENTITY: "entity_not_found"}
        if user_input[CONF_PROVIDER] == PROVIDER_GENERIC:
            return {}
        result = parse_prices(
            user_input[CONF_PROVIDER],
            state.state,
            dict(state.attributes),
            self.data.get(CONF_PROVIDER_OPTIONS, {}),
            dt_util.utcnow(),
        )
        if not result.prices:
            return {CONF_PRICE_ENTITY: "no_price_data"}
        return {}

    def _provider_options_schema(self) -> vol.Schema:
        opts = self.data.get(CONF_PROVIDER_OPTIONS, {})
        provider = self.data.get(CONF_PROVIDER)
        kind_default = opts.get("price_kind", "market" if provider == PROVIDER_EPEX else "consumer")
        fields: dict[Any, Any] = {
            vol.Required("price_kind", default=kind_default): sel.SelectSelector(
                sel.SelectSelectorConfig(
                    options=["market", "consumer"], translation_key="price_kind"
                )
            )
        }
        if provider == PROVIDER_GENERIC:
            for key in ("forecast_attribute", "start_key", "end_key", "value_key"):
                fields[vol.Optional(key, description={"suggested_value": opts.get(key)})] = str
            fields[vol.Optional("scale", description={"suggested_value": opts.get("scale")})] = (
                vol.Coerce(float)
            )
        return vol.Schema(fields)

    def _victron_schema(self, suggestions: dict[str, Any]) -> vol.Schema:
        entities = self.data.get(CONF_ENTITIES, {})
        fields: dict[Any, Any] = {
            vol.Optional(
                CONF_GX_DEVICE, description={"suggested_value": self.data.get(CONF_GX_DEVICE)}
            ): sel.DeviceSelector(
                sel.DeviceSelectorConfig(
                    filter=[
                        sel.DeviceFilterSelectorConfig(integration="victron_gx"),
                        sel.DeviceFilterSelectorConfig(integration="victron_mqtt"),
                    ]
                )
            ),
            vol.Required(
                CONF_CONTROL_METHOD, default=self.data.get(CONF_CONTROL_METHOD, CONTROL_TEMPORARY)
            ): sel.SelectSelector(
                sel.SelectSelectorConfig(
                    options=[CONTROL_TEMPORARY, CONTROL_PERMANENT],
                    translation_key="control_method",
                    mode=sel.SelectSelectorMode.LIST,
                )
            ),
        }
        for key in CONTROL_ROLES:
            value = entities.get(key) or suggestions.get(key)
            marker = vol.Required if key == "battery_soc" else vol.Optional
            fields[marker(key, description={"suggested_value": value})] = _entity_selector(key)
        return vol.Schema(fields)

    def _validate_victron(self, user_input: dict[str, Any]) -> dict[str, str]:
        errors = validate_roles(self.hass, user_input, CONTROL_ROLES)
        method = user_input.get(CONF_CONTROL_METHOD, CONTROL_TEMPORARY)
        needed = (
            "grid_setpoint_temporary" if method == CONTROL_TEMPORARY else "grid_setpoint_permanent"
        )
        if not user_input.get(needed):
            errors[needed] = "setpoint_required"
        return errors

    def _measurement_schema(self, suggestions: dict[str, Any]) -> vol.Schema:
        entities = self.data.get(CONF_ENTITIES, {})
        fields: dict[Any, Any] = {}
        for key in MEASUREMENT_ROLES:
            value = entities.get(key) or suggestions.get(key)
            if ROLE_BY_KEY[key].multiple and isinstance(value, str):
                value = [value]  # stored before the role accepted several entities
            fields[vol.Optional(key, description={"suggested_value": value})] = _entity_selector(
                key
            )
        return vol.Schema(fields)

    def _limits_schema(self) -> vol.Schema:
        limits = self.data.get(CONF_LIMITS, {})

        def opt(key: str) -> Any:
            return vol.Required(key, description={"suggested_value": limits.get(key)})

        return vol.Schema(
            {
                opt("battery_capacity_kwh"): _number(0.5, 1000, 0.1, "kWh"),
                opt("max_charge_power_w"): _number(100, 100000, 100, "W"),
                opt("max_discharge_power_w"): _number(100, 100000, 100, "W"),
                opt("max_grid_import_w"): _number(100, 200000, 100, "W"),
                opt("max_grid_export_w"): _number(100, 200000, 100, "W"),
                vol.Required("confirmed", default=bool(limits.get("confirmed", False))): bool,
            }
        )


class VictronSmartEssConfigFlow(_FlowLogic, ConfigFlow, domain=DOMAIN):
    VERSION = CONFIG_VERSION
    MINOR_VERSION = CONFIG_MINOR_VERSION

    def __init__(self) -> None:
        self.data: dict[str, Any] = {CONF_ENTITIES: {}, CONF_PROVIDER_OPTIONS: {}}
        self._title = NAME
        self._suggestions: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return VictronSmartEssOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate_price(user_input)
            if not errors:
                self._title = user_input.pop("name", NAME) or NAME
                self.data.update(user_input)
                if self.data[CONF_PROVIDER] == PROVIDER_ZONNEPLAN:
                    return await self.async_step_victron()
                return await self.async_step_provider_options()
        return self.async_show_form(
            step_id="user", data_schema=self._price_schema(True), errors=errors
        )

    async def async_step_provider_options(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self.data[CONF_PROVIDER_OPTIONS] = user_input
            return await self.async_step_victron()
        return self.async_show_form(
            step_id="provider_options", data_schema=self._provider_options_schema()
        )

    async def async_step_victron(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate_victron(user_input)
            if not errors:
                self.data[CONF_CONTROL_METHOD] = user_input.pop(CONF_CONTROL_METHOD)
                self.data[CONF_GX_DEVICE] = user_input.pop(CONF_GX_DEVICE, None)
                self.data[CONF_ENTITIES].update({k: v for k, v in user_input.items() if v})
                self._suggestions = detect_victron(self.hass, self.data[CONF_GX_DEVICE])
                return await self.async_step_measurements()
        else:
            self._suggestions = detect_victron(self.hass)
        return self.async_show_form(
            step_id="victron", data_schema=self._victron_schema(self._suggestions), errors=errors
        )

    async def async_step_measurements(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = validate_roles(self.hass, user_input, MEASUREMENT_ROLES)
            if not errors:
                self.data[CONF_ENTITIES].update({k: v for k, v in user_input.items() if v})
                return await self.async_step_limits()
        return self.async_show_form(
            step_id="measurements",
            data_schema=self._measurement_schema(self._suggestions),
            errors=errors,
        )

    async def async_step_limits(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self.data[CONF_LIMITS] = {
                **{k: user_input[k] for k in LIMIT_KEYS},
                "confirmed": bool(user_input["confirmed"]),
            }
            return await self.async_step_review()
        return self.async_show_form(step_id="limits", data_schema=self._limits_schema())

    async def async_step_review(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title=self._title, data=self.data)
        return self.async_show_form(
            step_id="review",
            data_schema=vol.Schema({}),
            description_placeholders={"table": review_markdown(self.hass, self.data)},
        )


class VictronSmartEssOptionsFlow(_FlowLogic, OptionsFlow):
    """Change entities, provider and limits later. Saved as options (entry reloads)."""

    def __init__(self) -> None:
        self.data: dict[str, Any] = {}
        self._suggestions: dict[str, Any] = {}

    def _load(self) -> None:
        if not self.data:
            merged = {**self.config_entry.data, **self.config_entry.options}
            self.data = {k: (dict(v) if isinstance(v, dict) else v) for k, v in merged.items()}
            self.data.setdefault(CONF_ENTITIES, {})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        self._load()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate_price(user_input)
            if not errors:
                self.data.update(user_input)
                if CONF_SELL_PRICE_ENTITY not in user_input:
                    self.data.pop(CONF_SELL_PRICE_ENTITY, None)
                if self.data[CONF_PROVIDER] == PROVIDER_ZONNEPLAN:
                    return await self.async_step_victron()
                return await self.async_step_provider_options()
        return self.async_show_form(
            step_id="init", data_schema=self._price_schema(False), errors=errors
        )

    async def async_step_provider_options(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self.data[CONF_PROVIDER_OPTIONS] = user_input
            return await self.async_step_victron()
        return self.async_show_form(
            step_id="provider_options", data_schema=self._provider_options_schema()
        )

    async def async_step_victron(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate_victron(user_input)
            if not errors:
                self.data[CONF_CONTROL_METHOD] = user_input.pop(CONF_CONTROL_METHOD)
                self.data[CONF_GX_DEVICE] = user_input.pop(CONF_GX_DEVICE, None)
                entities = {
                    k: v for k, v in self.data[CONF_ENTITIES].items() if k not in CONTROL_ROLES
                }
                entities.update({k: v for k, v in user_input.items() if v})
                self.data[CONF_ENTITIES] = entities
                return await self.async_step_measurements()
        return self.async_show_form(
            step_id="victron", data_schema=self._victron_schema({}), errors=errors
        )

    async def async_step_measurements(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = validate_roles(self.hass, user_input, MEASUREMENT_ROLES)
            if not errors:
                entities = {
                    k: v for k, v in self.data[CONF_ENTITIES].items() if k not in MEASUREMENT_ROLES
                }
                entities.update({k: v for k, v in user_input.items() if v})
                self.data[CONF_ENTITIES] = entities
                return await self.async_step_limits()
        return self.async_show_form(
            step_id="measurements", data_schema=self._measurement_schema({}), errors=errors
        )

    async def async_step_limits(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self.data[CONF_LIMITS] = {
                **{k: user_input[k] for k in LIMIT_KEYS},
                "confirmed": bool(user_input["confirmed"]),
            }
            return await self.async_step_review()
        return self.async_show_form(step_id="limits", data_schema=self._limits_schema())

    async def async_step_review(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=self.data)
        return self.async_show_form(
            step_id="review",
            data_schema=vol.Schema({}),
            description_placeholders={"table": review_markdown(self.hass, self.data)},
        )
