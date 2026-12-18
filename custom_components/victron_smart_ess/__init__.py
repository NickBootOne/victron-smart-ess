"""Victron Smart ESS – intelligent energy management for Home Assistant."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import CARD_FILE, CARD_URL, CONFIG_MINOR_VERSION, CONFIG_VERSION, DOMAIN
from .coordinator import VictronSmartEssConfigEntry, VictronSmartEssCoordinator
from .services import async_setup_services
from .storage.consumption import ConsumptionTracker
from .storage.history import HistoryTracker
from .storage.review import ReviewTracker
from .storage.settings import SettingsManager
from .websocket_api import async_register_websocket

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BUTTON,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    hass.data.setdefault(DOMAIN, {})
    async_register_websocket(hass)
    async_setup_services(hass)
    await _async_register_card(hass)
    return True


def _card_url(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    return f"{CARD_URL}?v={digest}"


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the bundled card and load it on every dashboard (no manual resource needed)."""
    if hass.data[DOMAIN].get("card_registered"):
        return
    path = Path(__file__).parent / "frontend" / CARD_FILE
    url = await hass.async_add_executor_job(_card_url, path)
    if url is None:
        _LOGGER.warning("Dashboard card bundle missing at %s", path)
        return
    try:
        await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), True)])
        from homeassistant.components.frontend import add_extra_js_url

        add_extra_js_url(hass, url)
    except AttributeError, KeyError:  # http/frontend not loaded (e.g. tests)
        _LOGGER.debug("Frontend not available; card not registered")
        return
    hass.data[DOMAIN]["card_registered"] = True


async def async_setup_entry(hass: HomeAssistant, entry: VictronSmartEssConfigEntry) -> bool:
    coordinator = VictronSmartEssCoordinator(hass, entry)
    await coordinator.async_setup()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_options))
    return True


async def _async_reload_on_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: VictronSmartEssConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove stored settings and history of a deleted entry."""
    from .coordinator import limits_from_entry

    await SettingsManager(hass, entry.entry_id, limits_from_entry(entry)).async_remove()
    await HistoryTracker(hass, entry.entry_id).async_remove()
    await ConsumptionTracker(hass, entry.entry_id).async_remove()
    await ReviewTracker(hass, entry.entry_id).async_remove()


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate config entries to the current schema without losing user values."""
    if entry.version > CONFIG_VERSION:
        _LOGGER.error(
            "Config entry %s is from a newer version; downgrade not supported", entry.entry_id
        )
        return False
    data: dict[str, Any] = dict(entry.data)
    # Version 1.0 -> 1.1: limits gained an explicit "confirmed" flag (default False).
    if entry.version == 1 and entry.minor_version < 1:
        limits = dict(data.get("limits") or {})
        limits.setdefault("confirmed", False)
        data["limits"] = limits
    hass.config_entries.async_update_entry(
        entry, data=data, version=CONFIG_VERSION, minor_version=CONFIG_MINOR_VERSION
    )
    return True
