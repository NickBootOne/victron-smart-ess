"""Constants for Victron Smart ESS."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "victron_smart_ess"
NAME: Final = "Victron Smart ESS"
VERSION: Final = "2026.12.23"  # kept in sync by scripts/version.py

# Config entry schema version (independent of the software version)
CONFIG_VERSION: Final = 1
CONFIG_MINOR_VERSION: Final = 1

# Config entry keys
CONF_PROVIDER: Final = "provider"
CONF_PRICE_ENTITY: Final = "price_entity"
CONF_SELL_PRICE_ENTITY: Final = "sell_price_entity"
CONF_PROVIDER_OPTIONS: Final = "provider_options"
CONF_ENTITIES: Final = "entities"
CONF_CONTROL_METHOD: Final = "control_method"
CONF_LIMITS: Final = "limits"
CONF_GX_DEVICE: Final = "gx_device"

CONTROL_TEMPORARY: Final = "temporary"
CONTROL_PERMANENT: Final = "permanent"

# Permanent setpoint writes go to flash: limit how often they happen.
PERMANENT_MIN_WRITE_INTERVAL_S: Final = 60
# While a full battery is held the setpoint follows the house; with the permanent setpoint
# only when the difference is at least this large.
PERMANENT_HOLD_DEADBAND_W: Final = 300

UPDATE_INTERVAL_S: Final = 30

CARD_FILE: Final = "victron-smart-ess-card.js"
CARD_URL: Final = f"/api/{DOMAIN}/{CARD_FILE}"

STORAGE_VERSION: Final = 1
STORAGE_MINOR_VERSION: Final = 1

SERVICE_SET_MODE: Final = "set_mode"
SERVICE_SET_SLOT: Final = "set_slot_override"
SERVICE_CLEAR_OVERRIDES: Final = "clear_overrides"
SERVICE_RECALCULATE: Final = "recalculate"
SERVICE_UPDATE_SETTINGS: Final = "update_settings"
