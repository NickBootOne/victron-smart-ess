"""Versioned persistent settings, manual overrides and runtime state.

All paths that change settings (number/switch/select entities, the dashboard card,
services) go through :class:`SettingsManager` so validation happens in one place.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from ..const import DOMAIN, STORAGE_MINOR_VERSION, STORAGE_VERSION
from ..engine.settings import InstallationLimits, Settings, validate_settings

_LOGGER = logging.getLogger(__name__)


class SettingsValidationError(ValueError):
    """Raised when a settings change is invalid."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__(", ".join(errors))
        self.errors = errors


class _VersionedStore(Store[dict[str, Any]]):
    async def _async_migrate_func(
        self, old_major_version: int, old_minor_version: int, old_data: dict[str, Any]
    ) -> dict[str, Any]:
        return migrate_storage(old_major_version, old_minor_version, old_data)


def migrate_storage(major: int, minor: int, data: dict[str, Any]) -> dict[str, Any]:
    """Migrate stored data to the current schema. Never drops user values.

    Version history:
    * 1.1 – initial schema {settings, overrides, runtime}.
    """
    data = dict(data or {})
    data.setdefault("settings", {})
    data.setdefault("overrides", {})
    data.setdefault("runtime", {})
    return data


class SettingsManager:
    def __init__(self, hass: HomeAssistant, entry_id: str, limits: InstallationLimits) -> None:
        self.hass = hass
        self.limits = limits
        self._store = _VersionedStore(
            hass,
            STORAGE_VERSION,
            f"{DOMAIN}.{entry_id}",
            minor_version=STORAGE_MINOR_VERSION,
        )
        self.settings = Settings()
        self.overrides: dict[str, str] = {}
        self.runtime: dict[str, Any] = {}
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        data = migrate_storage(STORAGE_VERSION, STORAGE_MINOR_VERSION, data)
        self.settings = Settings.from_dict(data["settings"])
        errors = validate_settings(self.settings)
        if errors:
            _LOGGER.warning(
                "Stored settings invalid (%s); keeping them but control may block", errors
            )
        self.overrides = {k: v for k, v in data["overrides"].items() if isinstance(v, str)}
        self.runtime = dict(data["runtime"])
        self._prune_overrides()

    def _data(self) -> dict[str, Any]:
        return {
            "settings": self.settings.to_dict(),
            "overrides": self.overrides,
            "runtime": self.runtime,
        }

    @callback
    def async_schedule_save(self) -> None:
        self._store.async_delay_save(self._data, 2)

    async def async_save(self) -> None:
        await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        await self._store.async_remove()

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)

        def remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    @callback
    def update(self, changes: dict[str, Any]) -> Settings:
        """Validate and apply a partial settings update. Raises SettingsValidationError."""
        current = self.settings.to_dict()
        tariff_changes = changes.pop("tariff", None) if "tariff" in changes else None
        unknown = [k for k in changes if k not in current]
        if unknown:
            raise SettingsValidationError([f"unknown_setting:{k}" for k in unknown])
        current.update(changes)
        if tariff_changes:
            current["tariff"].update(tariff_changes)
        candidate = Settings.from_dict(current)
        errors = validate_settings(candidate, self.limits)
        if errors:
            raise SettingsValidationError(errors)
        if not candidate.simulation and not self.limits.confirmed:
            raise SettingsValidationError(["limits_not_confirmed"])
        self.settings = candidate
        self.async_schedule_save()
        self._notify()
        return candidate

    @callback
    def reset_defaults(self) -> None:
        """Restore trading defaults; keeps mode, simulation and notification target."""
        old = self.settings
        fresh = Settings()
        fresh.control_mode = old.control_mode
        fresh.simulation = old.simulation
        fresh.notify_target = old.notify_target
        fresh.notify_events = old.notify_events
        self.settings = fresh
        self.async_schedule_save()
        self._notify()

    # ------------------------------------------------------------ overrides
    @callback
    def set_override(self, key: str, value: str | None) -> None:
        if value in (None, "", "auto"):
            self.overrides.pop(key, None)
        elif value in ("charge", "sell", "idle", "block"):
            self.overrides[key] = value
        else:
            raise SettingsValidationError(["invalid_override"])
        self.async_schedule_save()
        self._notify()

    @callback
    def clear_overrides(self) -> None:
        self.overrides.clear()
        self.async_schedule_save()
        self._notify()

    def _prune_overrides(self) -> None:
        cutoff = datetime.now(UTC) - timedelta(days=1)
        for key in list(self.overrides):
            try:
                if datetime.fromisoformat(key) < cutoff:
                    del self.overrides[key]
            except ValueError:
                del self.overrides[key]
