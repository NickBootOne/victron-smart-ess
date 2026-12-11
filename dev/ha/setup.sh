#!/usr/bin/env bash
# Set up the test Home Assistant in WSL/Linux. Safe to run again.
# Usage (from Windows): wsl bash dev/ha/setup.sh
# Needs once, as root: apt-get install python3-venv python3-dev build-essential ffmpeg libturbojpeg0
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
VENV="${VSE_HA_VENV:-$HOME/.venvs/vse-ha}"
CONF="${VSE_HA_CONFIG:-$HOME/.vse-ha/config}"

[ -x "$VENV/bin/hass" ] || { python3 -m venv "$VENV"; "$VENV/bin/pip" install -q --upgrade pip; }
"$VENV/bin/pip" install -q --upgrade homeassistant
# Built from source; without them the frontend cannot load the list of actions.
"$VENV/bin/pip" install -q pymicro-vad pyspeex-noise
mkdir -p "$CONF/custom_components"
cp "$REPO/dev/ha/configuration.yaml" "$REPO/dev/ha/vse-dashboard.yaml" "$CONF/"
ln -sfn "$REPO/custom_components/victron_smart_ess" "$CONF/custom_components/victron_smart_ess"
ln -sfn "$REPO/dev/ha/custom_components/vse_sim" "$CONF/custom_components/vse_sim"
echo "Home Assistant $("$VENV/bin/hass" --version) ready in $CONF"
