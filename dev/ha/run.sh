#!/usr/bin/env bash
# Start the test Home Assistant on http://localhost:8123 (Ctrl+C stops it).
set -euo pipefail
VENV="${VSE_HA_VENV:-$HOME/.venvs/vse-ha}"
CONF="${VSE_HA_CONFIG:-$HOME/.vse-ha/config}"
exec "$VENV/bin/hass" -c "$CONF" "$@"
