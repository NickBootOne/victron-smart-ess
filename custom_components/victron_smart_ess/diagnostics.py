"""Diagnostics download (Settings -> Devices & services -> Download diagnostics)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import VictronSmartEssConfigEntry

TO_REDACT = {"notify_target", "title", "latitude", "longitude"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: VictronSmartEssConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    snapshot = coordinator.snapshot_dict()
    # keep the export compact: today's/tomorrow's plan is enough for troubleshooting
    return async_redact_data(
        {
            "entry": {
                "version": entry.version,
                "minor_version": entry.minor_version,
                "data": dict(entry.data),
                "options": dict(entry.options),
            },
            "snapshot": snapshot,
            "notifications_sent": coordinator.notifier.sent[-20:],
        },
        TO_REDACT,
    )
