"""Onboard the test Home Assistant and add Victron Smart ESS with the simulated entities.

Runs against http://127.0.0.1:8123 using only the standard library. The test owner account
gets a random password, stored in ~/.vse-ha/credentials.json (mode 600, outside the repo).
Safe to run again: finished steps are skipped. Usage: wsl python3 dev/ha/onboard.py
"""

from __future__ import annotations

import json
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

BASE = "http://127.0.0.1:8123"
CLIENT_ID = f"{BASE}/"
CREDENTIALS = Path.home() / ".vse-ha" / "credentials.json"
DOMAIN = "victron_smart_ess"
PRICE = "sensor.sim_zonneplan_current_quarter_hourly_electricity_tariff"
STEP_DATA: dict[str, Any] = {
    "name": "Victron Smart ESS",
    "provider": "zonneplan",
    "price_entity": PRICE,
    "price_kind": "consumer",
    "control_method": "temporary",
    "battery_soc": "sensor.gx_sim_battery_soc",
    "grid_setpoint_temporary": "number.gx_sim_grid_setpoint_ram",
    "grid_setpoint_permanent": "number.gx_sim_grid_setpoint",
    "dess_mode": "select.gx_sim_dess_mode",
    "ess_mode": "select.gx_sim_ess_mode",
    "active_soc_limit": "number.gx_sim_active_soc_limit",
    "battery_life_state": "sensor.gx_sim_batterylife_state",
    "max_feed_in": "number.gx_sim_max_feed_in",
    "battery_power": "sensor.gx_sim_battery_power",
    "grid_power": "sensor.gx_sim_grid_power",
    "pv_power": "sensor.gx_sim_pv_power",
    "solar_forecast_today": "sensor.gx_sim_energy_production_today",
    "solar_forecast_tomorrow": "sensor.gx_sim_energy_production_tomorrow",
    "battery_voltage": "sensor.gx_sim_battery_voltage",
    "battery_temperature": "sensor.gx_sim_battery_temperature",
    "charge_current_limit": ["sensor.gx_sim_charge_current_limit"],
    "discharge_current_limit": ["sensor.gx_sim_discharge_current_limit"],
    "battery_capacity_kwh": 32,
    "max_charge_power_w": 12000,
    "max_discharge_power_w": 12000,
    "max_grid_import_w": 15000,
    "max_grid_export_w": 12000,
    "confirmed": False,
}


def call(
    method: str, path: str, body: Any = None, token: str | None = None, form: bool = False
) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    return json.loads(raw) if raw else None


def onboarding_steps() -> dict[str, bool]:
    """Wait for Home Assistant; return the onboarding steps ({} once onboarding is done)."""
    for _ in range(120):
        try:
            return {s["step"]: s["done"] for s in call("GET", "/api/onboarding")}
        except urllib.error.HTTPError as err:
            if err.code == 404:  # onboarding finished: the endpoint is removed
                return {}
            time.sleep(2)
        except urllib.error.URLError, ConnectionError:
            time.sleep(2)
    sys.exit("Home Assistant did not start on port 8123; run dev/ha/run.sh first.")


def token_from_code(code: str) -> str:
    grant = {"grant_type": "authorization_code", "code": code, "client_id": CLIENT_ID}
    return call("POST", "/auth/token", grant, form=True)["access_token"]


def login(creds: dict[str, str]) -> str:
    flow = call(
        "POST",
        "/auth/login_flow",
        {"client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID},
    )
    result = call("POST", f"/auth/login_flow/{flow['flow_id']}", {"client_id": CLIENT_ID, **creds})
    return token_from_code(result["result"])


def onboard(steps: dict[str, bool]) -> str:
    """Finish whatever onboarding is left; steps is {} once onboarding is complete."""
    if not steps or steps.get("user"):
        token = login(json.loads(CREDENTIALS.read_text()))
    else:
        creds = {"username": "test", "password": secrets.token_urlsafe(18)}
        CREDENTIALS.parent.mkdir(parents=True, exist_ok=True)
        CREDENTIALS.write_text(json.dumps(creds))
        CREDENTIALS.chmod(0o600)
        user = {"client_id": CLIENT_ID, "name": "Test", "language": "nl", **creds}
        token = token_from_code(call("POST", "/api/onboarding/users", user)["auth_code"])
    for step, body in (
        ("core_config", {}),
        ("analytics", {}),
        ("integration", {"client_id": CLIENT_ID, "redirect_uri": CLIENT_ID}),
    ):
        if steps and not steps.get(step):
            call("POST", f"/api/onboarding/{step}", body, token)
    return token


def add_integration(token: str) -> None:
    entries = call("GET", "/api/config/config_entries/entry", token=token)
    if any(e["domain"] == DOMAIN for e in entries):
        print("Victron Smart ESS is already set up.")
        return
    step = call("POST", "/api/config/config_entries/flow", {"handler": DOMAIN}, token)
    while step.get("type") in ("form", "menu"):
        if step["type"] == "menu":  # help to get Zonneplan ONE: use the simulated sensor
            choice = {"next_step_id": "price_entity"}
            step = call("POST", f"/api/config/config_entries/flow/{step['flow_id']}", choice, token)
            continue
        fields = {f["name"] for f in step.get("data_schema", [])}
        data = {k: v for k, v in STEP_DATA.items() if k in fields}
        step = call("POST", f"/api/config/config_entries/flow/{step['flow_id']}", data, token)
        if step.get("errors"):
            sys.exit(f"Step {step['step_id']} failed: {step['errors']}")
    if step.get("type") != "create_entry":
        sys.exit(f"Unexpected flow result: {step}")
    print("Victron Smart ESS added (starts in simulation mode).")


def main() -> None:
    token = onboard(onboarding_steps())
    add_integration(token)
    print(f"Open {BASE}/victron-smart-ess/card  (user 'test', password in {CREDENTIALS})")


if __name__ == "__main__":
    main()
