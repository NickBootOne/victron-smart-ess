"""WebSocket API used by the dashboard card.

The card never computes trading logic: it subscribes to the backend snapshot (plan,
decision, safety, readings) and sends settings changes back through the same validating
SettingsManager the entities use.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import VictronSmartEssCoordinator
from .storage.settings import SettingsValidationError


def _coordinator(hass: HomeAssistant, entry_id: str | None) -> VictronSmartEssCoordinator | None:
    entries = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED and (entry_id in (None, "", e.entry_id))
    ]
    if not entries:
        return None
    return entries[0].runtime_data


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    for handler in (
        ws_entries,
        ws_subscribe,
        ws_update_settings,
        ws_set_mode,
        ws_set_slot,
        ws_clear_overrides,
        ws_reset_settings,
        ws_recalculate,
        ws_review,
    ):
        websocket_api.async_register_command(hass, handler)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/entries"})
@callback
def ws_entries(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(
        msg["id"],
        [
            {"entry_id": e.entry_id, "title": e.title, "loaded": e.state is ConfigEntryState.LOADED}
            for e in hass.config_entries.async_entries(DOMAIN)
        ],
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/subscribe", vol.Optional("entry_id"): vol.Any(str, None)}
)
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _coordinator(hass, msg.get("entry_id"))
    if coordinator is None:
        connection.send_error(msg["id"], "not_found", "No loaded Victron Smart ESS entry")
        return

    @callback
    def push() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], coordinator.snapshot_dict()))

    remove_coord = coordinator.async_add_listener(push)
    remove_settings = coordinator.settings_manager.add_listener(push)

    @callback
    def unsubscribe() -> None:
        remove_coord()
        remove_settings()

    connection.subscriptions[msg["id"]] = unsubscribe
    connection.send_result(msg["id"])
    push()


def _with_coordinator(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> VictronSmartEssCoordinator | None:
    coordinator = _coordinator(hass, msg.get("entry_id"))
    if coordinator is None:
        connection.send_error(msg["id"], "not_found", "No loaded Victron Smart ESS entry")
    return coordinator


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/update_settings",
        vol.Optional("entry_id"): vol.Any(str, None),
        vol.Required("changes"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_update_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _with_coordinator(hass, connection, msg)
    if coordinator is None:
        return
    try:
        coordinator.settings_manager.update(dict(msg["changes"]))
    except SettingsValidationError as err:
        connection.send_error(msg["id"], "invalid_settings", ", ".join(err.errors))
        return
    connection.send_result(msg["id"], {"settings": coordinator.settings.to_dict()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_mode",
        vol.Optional("entry_id"): vol.Any(str, None),
        vol.Required("mode"): str,
        vol.Optional("duration_min"): vol.All(int, vol.Range(min=1, max=1440)),
    }
)
@websocket_api.async_response
async def ws_set_mode(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _with_coordinator(hass, connection, msg)
    if coordinator is None:
        return
    try:
        await coordinator.async_set_mode(msg["mode"], msg.get("duration_min"))
    except (SettingsValidationError, ValueError) as err:
        connection.send_error(msg["id"], "invalid_mode", str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_slot",
        vol.Optional("entry_id"): vol.Any(str, None),
        vol.Required("start"): str,
        vol.Required("action"): vol.In(["auto", "charge", "sell", "idle", "block"]),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_slot(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _with_coordinator(hass, connection, msg)
    if coordinator is None:
        return
    try:
        coordinator.settings_manager.set_override(msg["start"], msg["action"])
    except SettingsValidationError as err:
        connection.send_error(msg["id"], "invalid_override", ", ".join(err.errors))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/clear_overrides",
        vol.Optional("entry_id"): vol.Any(str, None),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_clear_overrides(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _with_coordinator(hass, connection, msg)
    if coordinator is None:
        return
    coordinator.settings_manager.clear_overrides()
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/reset_settings", vol.Optional("entry_id"): vol.Any(str, None)}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_reset_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _with_coordinator(hass, connection, msg)
    if coordinator is None:
        return
    coordinator.settings_manager.reset_defaults()
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/recalculate", vol.Optional("entry_id"): vol.Any(str, None)}
)
@websocket_api.async_response
async def ws_recalculate(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    coordinator = _with_coordinator(hass, connection, msg)
    if coordinator is None:
        return
    await coordinator.async_request_refresh()
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/review", vol.Optional("entry_id"): vol.Any(str, None)}
)
@callback
def ws_review(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Planned versus actual per quarter for yesterday and today (fetched on demand)."""
    coordinator = _coordinator(hass, msg.get("entry_id"))
    if coordinator is None:
        connection.send_error(msg["id"], "not_found", "No loaded Victron Smart ESS entry")
        return
    connection.send_result(
        msg["id"], coordinator.review.report(dt_util.utcnow(), dt_util.get_default_time_zone())
    )
