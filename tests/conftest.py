"""Shared fixtures for Home Assistant integration tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES = Path(__file__).parent / "fixtures"

# Example entity IDs from the owner's installation – used ONLY as test fixtures.
SOC = "sensor.garage_gx_device_dc_battery_charge"
RAM = "number.gx_device_ac_grid_setpoint"
PERMANENT = "number.gx_device_ac_power_setpoint"
DESS = "select.gx_device_dess_mode"
ESS = "select.gx_device_ess_mode"
PRICE = "sensor.zonneplan_current_quarter_hourly_electricity_tariff"
PV = "sensor.kwh_meter_pv_huawei_vermogen"
GRID = "sensor.3_fase_meter_meterkast_power"
EV = "sensor.kwh_meter_laadpaal_vermogen"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(request: pytest.FixtureRequest) -> None:
    """Enable custom integrations for tests that use hass."""
    if "hass" in request.fixturenames:
        request.getfixturevalue("enable_custom_integrations")


def zonneplan_state() -> dict[str, Any]:
    return json.loads((FIXTURES / "zonneplan_quarter_hourly.json").read_text())


def set_states(hass: Any, soc: str = "50", dess: str = "off", ram: str = "unknown") -> None:
    fx = zonneplan_state()
    hass.states.async_set(PRICE, fx["state"], fx["attributes"])
    hass.states.async_set(SOC, soc, {"unit_of_measurement": "%", "device_class": "battery"})
    hass.states.async_set(RAM, ram, {"unit_of_measurement": "W", "min": -32767, "max": 32767})
    hass.states.async_set(PERMANENT, "-30", {"unit_of_measurement": "W"})
    hass.states.async_set(DESS, dess, {"options": ["off", "auto_vrm", "buy", "sell", "node_red"]})
    hass.states.async_set(ESS, "optimized_with_battery_life", {})
    hass.states.async_set(PV, "1200", {"unit_of_measurement": "W", "device_class": "power"})
    hass.states.async_set(GRID, "350", {"unit_of_measurement": "W", "device_class": "power"})
    hass.states.async_set(EV, "0", {"unit_of_measurement": "kW", "device_class": "power"})


def entry_data(confirmed: bool = True, method: str = "temporary") -> dict[str, Any]:
    return {
        "provider": "zonneplan",
        "price_entity": PRICE,
        "provider_options": {},
        "control_method": method,
        "gx_device": None,
        "entities": {
            "battery_soc": SOC,
            "grid_setpoint_temporary": RAM,
            "grid_setpoint_permanent": PERMANENT,
            "dess_mode": DESS,
            "ess_mode": ESS,
            "pv_power": PV,
            "grid_power": GRID,
            "ev_charger_power": EV,
        },
        "limits": {
            "battery_capacity_kwh": 32,
            "max_charge_power_w": 12000,
            "max_discharge_power_w": 10000,
            "max_grid_import_w": 17000,
            "max_grid_export_w": 17000,
            "confirmed": confirmed,
        },
    }
