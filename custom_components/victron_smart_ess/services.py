"""Service actions (optional; everything is also available in the GUI)."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    SERVICE_CLEAR_OVERRIDES,
    SERVICE_RECALCULATE,
    SERVICE_SET_MODE,
    SERVICE_SET_SLOT,
    SERVICE_UPDATE_SETTINGS,
)
from .coordinator import VictronSmartEssCoordinator
from .engine.planner import slot_key
from .engine.settings import ControlMode
from .storage.settings import SettingsValidationError

ENTRY = vol.Optional("config_entry_id")


def _coordinators(hass: HomeAssistant, call: ServiceCall) -> list[VictronSmartEssCoordinator]:
    wanted = call.data.get("config_entry_id")
    result = [
        e.runtime_data
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED and wanted in (None, e.entry_id)
    ]
    if not result:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_not_found")
    return result


def _invalid(err: SettingsValidationError) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="invalid_settings",
        translation_placeholders={"errors": ", ".join(err.errors)},
    )


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    async def set_mode(call: ServiceCall) -> None:
        for c in _coordinators(hass, call):
            try:
                await c.async_set_mode(call.data["mode"], call.data.get("duration"))
            except SettingsValidationError as err:
                raise _invalid(err) from err

    async def set_slot(call: ServiceCall) -> None:
        for c in _coordinators(hass, call):
            try:
                c.settings_manager.set_override(slot_key(call.data["start"]), call.data["action"])
            except SettingsValidationError as err:
                raise _invalid(err) from err

    async def clear(call: ServiceCall) -> None:
        for c in _coordinators(hass, call):
            c.settings_manager.clear_overrides()

    async def recalc(call: ServiceCall) -> None:
        for c in _coordinators(hass, call):
            await c.async_request_refresh()

    async def update(call: ServiceCall) -> None:
        for c in _coordinators(hass, call):
            try:
                c.settings_manager.update(dict(call.data["settings"]))
            except SettingsValidationError as err:
                raise _invalid(err) from err

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_MODE,
        set_mode,
        vol.Schema(
            {
                ENTRY: cv.string,
                vol.Required("mode"): vol.In([str(m) for m in ControlMode]),
                vol.Optional("duration"): vol.All(vol.Coerce(int), vol.Range(min=1, max=1440)),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_SLOT,
        set_slot,
        vol.Schema(
            {
                ENTRY: cv.string,
                vol.Required("start"): cv.datetime,
                vol.Required("action"): vol.In(["auto", "charge", "sell", "idle", "block"]),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CLEAR_OVERRIDES, clear, vol.Schema({ENTRY: cv.string})
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RECALCULATE, recalc, vol.Schema({ENTRY: cv.string})
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_SETTINGS,
        update,
        vol.Schema({ENTRY: cv.string, vol.Required("settings"): dict}),
    )
