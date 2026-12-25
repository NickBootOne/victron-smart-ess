"""Config flow and options flow.

Steps: price provider -> (help to get Zonneplan ONE) -> price entity -> (provider options)
-> Victron control entities -> measurements ->
installation limits -> review. The review step shows every selected entity with its
current value, availability and validation result before anything is saved.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector as sel
from homeassistant.helpers.translation import async_get_translations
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
from .detection import detect_price_entity, detect_victron, zonneplan_help_step
from .providers import PROVIDER_EPEX, PROVIDER_GENERIC, PROVIDER_ZONNEPLAN, parse_prices
from .victron.catalog import ROLE_BY_KEY, validate_unit, writable_conflicts

# My Home Assistant links open in a new tab, so the wizard stays open.
MY = "https://my.home-assistant.io/redirect"
ZONNEPLAN_LINKS = {
    "hacs_url": f"{MY}/hacs_repository/?owner=fsaris"
    "&repository=home-assistant-zonneplan-one&category=integration",
    "setup_url": f"{MY}/config_flow_start/?domain=zonneplan_one",
    "integration_url": f"{MY}/integration/?domain=zonneplan_one",
}

CONTROL_ROLES = (
    "battery_soc",
    "grid_setpoint_temporary",
    "grid_setpoint_permanent",
    "dess_mode",
    "ess_mode",
    "active_soc_limit",
    "battery_life_state",
    "max_feed_in",
    "max_discharge",
)
# Read-only roles added after the first release: also suggested when an existing
# installation is changed. The other roles keep what the user chose, also when empty.
LATER_ROLES = ("active_soc_limit", "battery_life_state")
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


async def _review_texts(hass: HomeAssistant) -> tuple[dict[str, str], dict[str, str]]:
    """(role names, review texts) in the language of this Home Assistant."""
    language = hass.config.language
    fields = await async_get_translations(hass, language, "config", [DOMAIN])
    names = {
        key.rsplit(".", 1)[1]: text
        for step in ("price_entity", "victron", "measurements")
        for key, text in fields.items()
        if key.startswith(f"component.{DOMAIN}.config.step.{step}.data.")
    }
    selectors = await async_get_translations(hass, language, "selector", [DOMAIN])
    prefix = f"component.{DOMAIN}.selector.review.options."
    texts = {k.removeprefix(prefix): v for k, v in selectors.items() if k.startswith(prefix)}
    return names, texts


async def review_markdown(hass: HomeAssistant, data: dict[str, Any]) -> str:
    """Markdown table of all selected entities with value, availability and status."""
    names, texts = await _review_texts(hass)

    def t(key: str) -> str:
        return texts.get(key, key)

    entities: dict[str, Any] = data.get(CONF_ENTITIES, {})
    method = data.get(CONF_CONTROL_METHOD, CONTROL_TEMPORARY)
    lines = [
        f"| | {t('role')} | {t('entity')} | {t('value')} | {t('status')} |",
        "|---|---|---|---|---|",
    ]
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
        name = names.get(key, key)
        required = (
            key in ("price_entity", "battery_soc")
            or (key == "grid_setpoint_temporary" and method == CONTROL_TEMPORARY)
            or (key == "grid_setpoint_permanent" and method == CONTROL_PERMANENT)
        )
        if not entity_id:
            icon = "⛔" if required else "➖"
            status = t("missing") if required else t("not_configured")
            lines.append(f"| {icon} | {name} | – | – | {status} |")
            continue
        state = hass.states.get(entity_id)
        if state is None:
            lines.append(f"| ⛔ | {name} | `{entity_id}` | – | {t('not_found')} |")
            continue
        unit = state.attributes.get("unit_of_measurement") or ""
        value_text = f"{state.state} {unit}".strip()
        if len(value_text) > 24:
            value_text = value_text[:21] + "..."
        if state.state in UNAVAILABLE and key != "grid_setpoint_temporary":
            icon, status = "⚠️", t("unavailable")
        elif role is not None and not validate_unit(
            role, state.attributes.get("unit_of_measurement")
        ):
            icon, status = "⚠️", f"{t('wrong_unit')} {', '.join(role.units)}"
        else:
            icon, status = "✅", t("writable") if role and role.writable else t("ok")
        lines.append(f"| {icon} | {name} | `{entity_id}` | {value_text} | {status} |")
    return "\n".join(lines)


class _FlowLogic:
    """Shared step logic for the config flow and the options flow."""

    hass: HomeAssistant
    data: dict[str, Any]

    # Menu of the Zonneplan help steps; the last option goes back to the provider choice.
    _help_menu: tuple[str, ...]

    def _provider_fields(self) -> dict[Any, Any]:
        default = self.data.get(CONF_PROVIDER) or detect_price_entity(self.hass)[0]
        return {
            vol.Required(CONF_PROVIDER, default=default or PROVIDER_ZONNEPLAN): sel.SelectSelector(
                sel.SelectSelectorConfig(
                    options=[PROVIDER_ZONNEPLAN, PROVIDER_EPEX, PROVIDER_GENERIC],
                    translation_key="provider",
                    mode=sel.SelectSelectorMode.LIST,
                )
            )
        }

    def _price_entity_fields(self) -> dict[Any, Any]:
        default = (
            self.data.get(CONF_PRICE_ENTITY)
            or detect_price_entity(self.hass, self.data.get(CONF_PROVIDER))[1]
        )
        fields: dict[Any, Any] = {}
        price_key = (
            vol.Required(CONF_PRICE_ENTITY, default=default)
            if default
            else vol.Required(CONF_PRICE_ENTITY)
        )
        fields[price_key] = sel.EntitySelector(sel.EntitySelectorConfig(domain="sensor"))
        fields[
            vol.Optional(
                CONF_SELL_PRICE_ENTITY,
                description={"suggested_value": self.data.get(CONF_SELL_PRICE_ENTITY)},
            )
        ] = sel.EntitySelector(sel.EntitySelectorConfig(domain="sensor"))
        return fields

    def _show_zonneplan_help(self, step_id: str) -> ConfigFlowResult:
        return self.async_show_menu(
            step_id=step_id,
            menu_options=list(self._help_menu),
            description_placeholders=ZONNEPLAN_LINKS,
        )

    # A menu step is also called as a step when the frontend asks for it again.
    async def async_step_zonneplan_install(self, _: Any = None) -> ConfigFlowResult:
        return await self.async_step_zonneplan_check()

    async def async_step_zonneplan_setup(self, _: Any = None) -> ConfigFlowResult:
        return await self.async_step_zonneplan_check()

    async def async_step_zonneplan_waiting(self, _: Any = None) -> ConfigFlowResult:
        return await self.async_step_zonneplan_check()

    async def async_step_zonneplan_check(self, _: Any = None) -> ConfigFlowResult:
        """Show what is still missing for Zonneplan, or continue when everything is there."""
        if step_id := await zonneplan_help_step(self.hass):
            return self._show_zonneplan_help(step_id)
        return await self._zonneplan_ready()

    async def _zonneplan_ready(self) -> ConfigFlowResult:
        raise NotImplementedError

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
    _help_menu = ("zonneplan_check", "price_entity", "user")

    def __init__(self) -> None:
        self.data: dict[str, Any] = {CONF_ENTITIES: {}, CONF_PROVIDER_OPTIONS: {}}
        self._title = NAME
        self._suggestions: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return VictronSmartEssOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._title = user_input.get("name") or NAME
            self.data[CONF_PROVIDER] = user_input[CONF_PROVIDER]
            if self.data[CONF_PROVIDER] == PROVIDER_ZONNEPLAN:
                return await self.async_step_zonneplan_check()
            return await self.async_step_price_entity()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required("name", default=self._title): str, **self._provider_fields()}
            ),
        )

    async def _zonneplan_ready(self) -> ConfigFlowResult:
        return await self.async_step_price_entity()

    async def async_step_price_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate_price({**user_input, CONF_PROVIDER: self.data[CONF_PROVIDER]})
            if not errors:
                self.data.update(user_input)
                if self.data[CONF_PROVIDER] == PROVIDER_ZONNEPLAN:
                    return await self.async_step_victron()
                return await self.async_step_provider_options()
        return self.async_show_form(
            step_id="price_entity",
            data_schema=vol.Schema(self._price_entity_fields()),
            errors=errors,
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
            description_placeholders={"table": await review_markdown(self.hass, self.data)},
        )


class VictronSmartEssOptionsFlow(_FlowLogic, OptionsFlow):
    """Change entities, provider and limits later. Saved as options (entry reloads)."""

    _help_menu = ("zonneplan_check", "init")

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
            if user_input[CONF_PROVIDER] == PROVIDER_ZONNEPLAN and (
                step_id := await zonneplan_help_step(self.hass)
            ):
                return self._show_zonneplan_help(step_id)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({**self._provider_fields(), **self._price_entity_fields()}),
            errors=errors,
        )

    async def _zonneplan_ready(self) -> ConfigFlowResult:
        """Zonneplan ONE was added while the help was open: fill in its sensor."""
        self.data[CONF_PROVIDER] = PROVIDER_ZONNEPLAN
        self.data[CONF_PRICE_ENTITY] = detect_price_entity(self.hass, PROVIDER_ZONNEPLAN)[1]
        return await self.async_step_init()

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
        found = detect_victron(self.hass, self.data.get(CONF_GX_DEVICE))
        later = {k: v for k, v in found.items() if k in LATER_ROLES}
        return self.async_show_form(
            step_id="victron", data_schema=self._victron_schema(later), errors=errors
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
            description_placeholders={"table": await review_markdown(self.hass, self.data)},
        )
