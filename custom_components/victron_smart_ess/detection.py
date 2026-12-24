"""Auto-detection of price and Victron entities (hints only; the user confirms)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_custom_components

from .providers import PROVIDER_EPEX, PROVIDER_GENERIC, PROVIDER_ZONNEPLAN
from .victron.catalog import ROLES, Candidate, match_score

ZONNEPLAN_ONE = "zonneplan_one"


def _candidates(hass: HomeAssistant, config_entry_id: str | None = None) -> list[Candidate]:
    registry = er.async_get(hass)
    result: list[Candidate] = []
    for entry in registry.entities.values():
        if entry.disabled_by is not None:
            continue
        if config_entry_id and entry.config_entry_id != config_entry_id:
            continue
        state = hass.states.get(entry.entity_id)
        unit = (
            state.attributes.get("unit_of_measurement") if state else None
        ) or entry.unit_of_measurement
        result.append(
            Candidate(
                entity_id=entry.entity_id,
                platform=entry.platform,
                translation_key=entry.translation_key,
                unit=unit,
                device_class=entry.device_class or entry.original_device_class,
            )
        )
    known = {c.entity_id for c in result}
    if not config_entry_id:  # entities without registry entry (e.g. template/YAML)
        for state in hass.states.async_all():
            if state.entity_id not in known:
                result.append(
                    Candidate(state.entity_id, unit=state.attributes.get("unit_of_measurement"))
                )
    return result


def detect_victron(hass: HomeAssistant, device_id: str | None = None) -> dict[str, Any]:
    """Return {role: entity_id or [entity_ids]} suggestions."""
    config_entry_id = None
    if device_id:
        device = dr.async_get(hass).async_get(device_id)
        if device and device.primary_config_entry:
            config_entry_id = device.primary_config_entry
    candidates = _candidates(hass, config_entry_id)
    suggestions: dict[str, Any] = {}
    for role in ROLES:
        scored = sorted(
            ((match_score(role, c), c.entity_id) for c in candidates),
            key=lambda x: (-x[0], x[1]),
        )
        scored = [s for s in scored if s[0] > 0]
        if not scored:
            continue
        if role.key == "battery_soc_individual":
            continue  # individual batteries are not guessed
        suggestions[role.key] = [scored[0][1]] if role.multiple else scored[0][1]
    return suggestions


def detect_price_entity(
    hass: HomeAssistant, wanted: str | None = None
) -> tuple[str | None, str | None]:
    """Return (provider, entity_id) for the most likely price entity.

    ``wanted`` limits the search to one provider.
    """
    registry = er.async_get(hass)
    best: tuple[int, str, str] | None = None
    for entry in registry.entities.values():
        if entry.domain != "sensor" or entry.disabled_by is not None:
            continue
        state = hass.states.get(entry.entity_id)
        attrs = state.attributes if state else {}
        score, provider = 0, PROVIDER_GENERIC
        # Zonneplan ONE also has forecasts of gas prices and monthly costs.
        per_kwh = str(attrs.get("unit_of_measurement", "")).endswith("/kWh")
        if entry.platform == ZONNEPLAN_ONE and attrs.get("forecast") and per_kwh:
            provider = PROVIDER_ZONNEPLAN
            score = 100 + (50 if "quarter" in entry.entity_id else 0)
        elif entry.platform == "epex_spot" and "data" in attrs:
            provider = PROVIDER_EPEX
            score = 80 + (20 if "market_price" in entry.entity_id else 0)
        if wanted is not None and provider != wanted:
            continue
        if score and (best is None or score > best[0]):
            best = (score, provider, entry.entity_id)
    if best is None:
        return None, None
    return best[1], best[2]


async def zonneplan_help_step(hass: HomeAssistant) -> str | None:
    """Wizard step that helps with what is still missing for Zonneplan, None when ready."""
    if detect_price_entity(hass, PROVIDER_ZONNEPLAN)[1]:
        return None
    if hass.config_entries.async_entries(ZONNEPLAN_ONE, include_ignore=False):
        return "zonneplan_waiting"
    if ZONNEPLAN_ONE in await async_get_custom_components(hass):
        return "zonneplan_setup"
    return "zonneplan_install"
