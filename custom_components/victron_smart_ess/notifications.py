"""Transition-based notifications (no repeats while the state does not change)."""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant

from .engine.settings import Settings

_LOGGER = logging.getLogger(__name__)

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "title": "Victron Smart ESS",
        "charge_start": "Automatic charging started ({reason}).",
        "charge_stop": "Automatic charging stopped ({reason}).",
        "sell_start": "Automatic selling started ({reason}).",
        "sell_stop": "Automatic selling stopped ({reason}).",
        "negative_price": "Negative electricity price: {price} EUR/kWh.",
        "max_soc_reached": "Maximum charge SoC reached ({soc} %).",
        "battery_full": "Battery is completely full ({soc} %). Charge until full is switched off.",
        "min_sell_soc_reached": "Minimum sell SoC reached ({soc} %).",
        "sensor_unavailable": "Required sensor data unavailable: {detail}.",
        "communication_error": "Communication problem with the Victron setpoint: {detail}.",
        "action_blocked": "Planned action blocked: {detail}.",
        "safety_issue": "Safety issue, active control stopped: {detail}.",
        "recovered": "All safety checks are OK again.",
    },
    "nl": {
        "title": "Victron Smart ESS",
        "charge_start": "Automatisch laden gestart ({reason}).",
        "charge_stop": "Automatisch laden gestopt ({reason}).",
        "sell_start": "Automatisch verkopen gestart ({reason}).",
        "sell_stop": "Automatisch verkopen gestopt ({reason}).",
        "negative_price": "Negatieve stroomprijs: {price} EUR/kWh.",
        "max_soc_reached": "Maximale laad-SoC bereikt ({soc} %).",
        "battery_full": "De accu is echt vol ({soc} %). Laden tot echt vol is uitgeschakeld.",
        "min_sell_soc_reached": "Minimale verkoop-SoC bereikt ({soc} %).",
        "sensor_unavailable": "Benodigde sensorgegevens niet beschikbaar: {detail}.",
        "communication_error": "Communicatieprobleem met het Victron-setpoint: {detail}.",
        "action_blocked": "Geplande actie geblokkeerd: {detail}.",
        "safety_issue": "Veiligheidsprobleem, actieve aansturing gestopt: {detail}.",
        "recovered": "Alle veiligheidscontroles zijn weer in orde.",
    },
}


class Notifier:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._active: set[str] = set()
        self.sent: list[tuple[str, str]] = []

    def _text(self, event: str, **params: object) -> tuple[str, str]:
        lang = "nl" if (self.hass.config.language or "en").startswith("nl") else "en"
        table = MESSAGES[lang]
        try:
            return table["title"], table[event].format(**params)
        except KeyError, IndexError:
            return table["title"], event

    async def edge(self, settings: Settings, event: str, active: bool, **params: object) -> None:
        """Send ``event`` once when ``active`` becomes True; reset when it becomes False."""
        if not active:
            self._active.discard(event)
            return
        if event in self._active:
            return
        self._active.add(event)
        await self.send(settings, event, **params)

    async def send(self, settings: Settings, event: str, **params: object) -> None:
        if not settings.notify_events.get(event) or not settings.notify_target:
            return
        title, message = self._text(event, **params)
        target = settings.notify_target.strip()
        self.sent.append((event, message))
        try:
            if target.startswith("notify.") and self.hass.states.get(target) is not None:
                await self.hass.services.async_call(
                    "notify",
                    "send_message",
                    {"entity_id": target, "title": title, "message": message},
                    blocking=False,
                )
            else:
                service = target.removeprefix("notify.")
                if self.hass.services.has_service("notify", service):
                    await self.hass.services.async_call(
                        "notify", service, {"title": title, "message": message}, blocking=False
                    )
                else:
                    _LOGGER.warning("Notification target %s not found", target)
        except Exception:
            _LOGGER.exception("Sending notification failed")
