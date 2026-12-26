"""Home Assistant integration tests: setup, entities, simulation, control, unload."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest

pytest.importorskip("fcntl", reason="Home Assistant test harness needs a POSIX system (runs in CI)")

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.victron_smart_ess.const import DOMAIN
from custom_components.victron_smart_ess.diagnostics import async_get_config_entry_diagnostics
from custom_components.victron_smart_ess.engine.models import Action
from custom_components.victron_smart_ess.engine.planner import slot_key
from custom_components.victron_smart_ess.websocket_api import ws_review

from .conftest import (
    DESS,
    GRID,
    PERMANENT,
    PRICE,
    RAM,
    SOC,
    entry_data,
    set_states,
    zonneplan_state,
)

BATTERY_POWER = "sensor.garage_gx_device_dc_battery_power"
NOW = "2026-12-09T02:05:00+01:00"


async def setup_entry(hass: HomeAssistant, confirmed: bool = True, title: str = "Home", **kw):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data=entry_data(confirmed=confirmed, **kw),
        version=1,
        minor_version=1,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def writes(hass: HomeAssistant):
    """Record number.set_value calls.

    The real ``number`` component must be loaded first: setting up our number platform
    would otherwise load it later and replace the mock with the real entity service, so
    writes to the (non-existent) GX entity would silently go unrecorded.
    """
    assert await async_setup_component(hass, "number", {})
    await hass.async_block_till_done()
    return async_mock_service(hass, "number", "set_value")


async def test_setup_creates_entities_in_simulation(hass: HomeAssistant, freezer, writes) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    registry = er.async_get(hass)
    ids = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    for key in (
        "current_buy_price",
        "simulation",
        "control_mode",
        "charge_quarters",
        "recalculate",
    ):
        assert f"{entry.entry_id}_{key}" in ids
    sim = registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_simulation")
    assert hass.states.get(sim).state == "on"
    buy = registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_current_buy_price")
    assert 0 < float(hass.states.get(buy).state) < 1
    assert writes == []  # simulation: never a hardware command


async def test_simulation_never_writes_even_when_forced(
    hass: HomeAssistant, freezer, writes
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    coordinator = entry.runtime_data
    await coordinator.async_set_mode("force_charge")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.data.decision.action == "charge"
    assert coordinator.data.decision.setpoint_w in {12000, 8000}
    # errors, reloads and restarts in simulation must not write either
    hass.states.async_set(SOC, "unavailable")
    await coordinator.async_refresh()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert writes == []
    # sanity check: the mock really records calls, so the assertion above is meaningful
    await hass.services.async_call(
        "number", "set_value", {"entity_id": RAM, "value": 1}, blocking=True
    )
    assert len(writes) == 1


@pytest.mark.parametrize("method", ["temporary", "permanent"])
@pytest.mark.parametrize("mode", ["force_charge", "force_sell"])
async def test_switching_on_simulation_stops_active_action(
    hass: HomeAssistant, freezer, writes, method: str, mode: str
) -> None:
    entity = RAM if method == "temporary" else PERMANENT
    soc = "40" if mode == "force_charge" else "90"
    freezer.move_to(NOW)
    set_states(hass, soc=soc)
    entry = await setup_entry(hass, method=method)
    c = entry.runtime_data
    # Mode first: the permanent setpoint may change only once per minute, so an idle write
    # right before the action would postpone it.
    await c.async_set_mode(mode)
    c.settings_manager.update({"simulation": False})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert abs(writes[-1].data["value"]) >= 5000
    count = len(writes)
    c.settings_manager.update({"simulation": True})
    for _ in range(3):
        await c.async_refresh()
        await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert [w.data for w in writes[count:]] == [{"entity_id": entity, "value": -30}]


async def test_failed_hand_back_in_simulation_is_retried(
    hass: HomeAssistant, freezer, writes
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False})
    await c.async_set_mode("force_charge")
    await c.async_refresh()
    await hass.async_block_till_done()
    count = len(writes)
    hass.states.async_set(RAM, "unavailable")
    c.settings_manager.update({"simulation": True})
    for _ in range(2):
        await c.async_refresh()
        await hass.async_block_till_done()
    assert len(writes) == count
    assert "setpoint_not_restored" in c.data.safety.codes()
    issue_id = f"{entry.entry_id}_setpoint_not_restored"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    hass.states.async_set(RAM, "8000")
    for _ in range(2):
        await c.async_refresh()
        await hass.async_block_till_done()
    assert [w.data["value"] for w in writes[count:]] == [-30]
    assert "setpoint_not_restored" not in c.data.safety.codes()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_simulation_does_not_write_when_dess_took_over(
    hass: HomeAssistant, freezer, writes
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False})
    await c.async_set_mode("force_charge")
    await c.async_refresh()
    await hass.async_block_till_done()
    count = len(writes)
    hass.states.async_set(DESS, "auto_vrm")
    c.settings_manager.update({"simulation": True})
    await c.async_refresh()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(writes) == count


async def test_turning_off_simulation_requires_confirmed_limits(
    hass: HomeAssistant, freezer
) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass, confirmed=False)
    from custom_components.victron_smart_ess.storage.settings import SettingsValidationError

    with pytest.raises(SettingsValidationError):
        entry.runtime_data.settings_manager.update({"simulation": False})


async def test_active_force_charge_writes_ram_setpoint_and_unload_restores(
    hass: HomeAssistant, freezer, writes
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False})
    await c.async_set_mode("force_charge")
    await c.async_refresh()
    await hass.async_block_till_done()
    assert writes, "expected a setpoint write"
    assert writes[-1].data == {"entity_id": RAM, "value": 8000}
    count = len(writes)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(writes) == count + 1
    assert writes[-1].data == {"entity_id": RAM, "value": -30}


async def test_dess_active_blocks_all_writes(hass: HomeAssistant, freezer, writes) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40", dess="auto_vrm")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False})
    await c.async_set_mode("force_charge")
    await c.async_refresh()
    await hass.async_block_till_done()
    assert c.data.decision.controller == "dess"
    assert writes == []


async def test_unknown_soc_restores_normal_setpoint(hass: HomeAssistant, freezer, writes) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False})
    await c.async_set_mode("force_charge")
    await c.async_refresh()
    hass.states.async_set(SOC, "unknown")
    await c.async_refresh()
    await hass.async_block_till_done()
    assert c.data.decision.reason == "safety_block"
    assert writes[-1].data["value"] == -30


async def test_idle_with_cleared_override_stays_unblocked(
    hass: HomeAssistant, freezer, writes
) -> None:
    """The GX clears the RAM override while idle; that must not block later charging."""
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False, "control_mode": "normal_ess"})
    await c.async_refresh()
    assert writes[-1].data["value"] == -30
    for _ in range(5):
        c.actuator.state.written_since -= 60
        await c.async_refresh()
    assert "readback_mismatch" not in c.data.safety.codes()
    assert c.data.safety.control_allowed
    await c.async_set_mode("force_charge")
    await c.async_refresh()
    await hass.async_block_till_done()
    assert writes[-1].data["value"] == 8000


async def test_write_failures_block_control(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    c.settings_manager.update({"simulation": False})
    hass.states.async_set(RAM, "unavailable")
    await c.async_set_mode("force_charge")
    for _ in range(4):
        await c.async_refresh()
    assert "setpoint_entity_unavailable" in c.data.safety.codes()
    assert not c.data.safety.control_allowed


async def test_multiple_instances_are_independent(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    a = await setup_entry(hass, title="Nick")
    b = await setup_entry(hass, title="Oom")
    a.runtime_data.settings_manager.update({"charge_quarters": 10})
    assert b.runtime_data.settings.charge_quarters == 16
    registry = er.async_get(hass)
    ids_a = {e.unique_id for e in er.async_entries_for_config_entry(registry, a.entry_id)}
    ids_b = {e.unique_id for e in er.async_entries_for_config_entry(registry, b.entry_id)}
    assert ids_a.isdisjoint(ids_b)


async def test_settings_persist_across_reload(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    entry.runtime_data.settings_manager.update({"min_margin": 0.05, "strategy": "max_trading"})
    await entry.runtime_data.settings_manager.async_save()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.settings.min_margin == 0.05
    assert str(entry.runtime_data.settings.strategy) == "max_trading"


async def test_number_entity_validation(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "number", DOMAIN, f"{entry.entry_id}_minimum_discharge_soc"
    )
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "number", "set_value", {"entity_id": entity_id, "value": 99}, blocking=True
        )
    await hass.services.async_call(
        "number", "set_value", {"entity_id": entity_id, "value": 55}, blocking=True
    )
    assert entry.runtime_data.settings.min_sell_soc == 55


async def test_diagnostics_redacts(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    entry.runtime_data.settings_manager.update({"notify_target": "notify.mobile_app_secret"})
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["snapshot"]["settings"]["notify_target"] == "**REDACTED**"
    assert diag["snapshot"]["plan"]["slots"]


async def test_config_entry_migration(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    data = entry_data()
    del data["limits"]["confirmed"]
    entry = MockConfigEntry(domain=DOMAIN, data=data, version=1, minor_version=0)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 1
    assert entry.data["limits"]["confirmed"] is False
    assert entry.data["limits"]["battery_capacity_kwh"] == 32  # user values kept


async def test_services(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    await hass.services.async_call(DOMAIN, "set_mode", {"mode": "normal_ess"}, blocking=True)
    assert str(entry.runtime_data.settings.control_mode) == "normal_ess"
    await hass.services.async_call(
        DOMAIN,
        "set_slot_override",
        {"start": "2026-12-09T12:00:00+01:00", "action": "block"},
        blocking=True,
    )
    assert entry.runtime_data.settings_manager.overrides == {"2026-12-09T11:00:00+00:00": "block"}
    await hass.services.async_call(DOMAIN, "clear_overrides", {}, blocking=True)
    assert entry.runtime_data.settings_manager.overrides == {}


async def test_settings_change_on_small_installation_with_default_tiers(
    hass: HomeAssistant, freezer
) -> None:
    """Regression: default 10/12 kW tiers must not block changes below those limits."""
    freezer.move_to(NOW)
    set_states(hass)
    data = entry_data()
    data["limits"]["max_charge_power_w"] = 8000
    data["limits"]["max_discharge_power_w"] = 3000
    entry = MockConfigEntry(domain=DOMAIN, title="Small", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    manager = entry.runtime_data.settings_manager
    manager.update({"simulation": False})
    manager.update({"min_margin": 0.05})
    assert manager.settings.simulation is False
    assert manager.settings.min_margin == 0.05


async def test_solar_forecast_sets_daily_charge_target(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    hass.states.async_set("sensor.solar_today", "14000", {"unit_of_measurement": "Wh"})
    hass.states.async_set("sensor.solar_tomorrow", "unavailable", {"unit_of_measurement": "kWh"})
    data = entry_data()
    data["entities"]["solar_forecast_today"] = "sensor.solar_today"
    data["entities"]["solar_forecast_tomorrow"] = "sensor.solar_tomorrow"
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    await coordinator.async_refresh()
    assert coordinator.data.plan.days[0].charge_target_soc is None  # off by default

    coordinator.settings_manager.update({"solar_charging": True})
    await coordinator.async_refresh()
    today, tomorrow = coordinator.data.plan.days
    assert today.expected_solar_kwh == 14.0
    assert today.charge_target_reason == "sun_expected"
    assert today.charge_target_soc == 70.0  # 95 % - (14 - 6) kWh / 32 kWh
    assert tomorrow.charge_target_reason == "solar_unknown"
    assert "solar_forecast_unavailable" in coordinator.data.plan.notes
    switch = er.async_get(hass).async_get_entity_id(
        "switch", DOMAIN, f"{entry.entry_id}_solar_charging"
    )
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "on"


async def test_charging_does_not_flap_within_a_quarter(
    hass: HomeAssistant, freezer, writes
) -> None:
    """Issue #45: 80 % needs the running quarter, 81 % does not. It must be finished."""
    freezer.move_to("2026-12-09T23:02:00+01:00")
    midnight = datetime.fromisoformat("2026-12-09T00:00:00+01:00")
    prices = [0.36] * 92 + [0.20, 0.17, 0.16, 0.15] + [0.36] * 96
    forecast = [
        {
            "start_date": (midnight + timedelta(minutes=15 * i)).isoformat(),
            "end_date": (midnight + timedelta(minutes=15 * (i + 1))).isoformat(),
            "price_tax_included": {"amount": round(price * 1e7)},
        }
        for i, price in enumerate(prices)
    ]

    def states(soc: str) -> None:
        # The setpoint reads back what was written last, as on a real installation.
        set_states(hass, soc=soc, ram=str(writes[-1].data["value"]) if writes else "unknown")
        hass.states.async_set(PRICE, "0.20", {"forecast": forecast})
        hass.states.async_set("sensor.solar_today", "0", {"unit_of_measurement": "kWh"})

    states("81")
    data = entry_data()
    data["entities"]["solar_forecast_today"] = "sensor.solar_today"
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    c = entry.runtime_data
    c.settings_manager.update(
        {
            "simulation": False,
            "solar_charging": True,
            "strategy": "max_self_consumption",
            "min_margin": 0.5,
        }
    )

    async def action(soc: str) -> str:
        freezer.tick(30)
        states(soc)
        await c.async_refresh()
        await hass.async_block_till_done()
        return str(c.data.decision.action)

    assert await action("81") == "idle"  # not needed and not started: nothing to finish
    assert [await action(soc) for soc in ("80", "81", "80", "81", "82")] == ["charge"] * 5
    assert writes[-1].data["value"] == 8000
    assert await action("95") == "idle"  # the target still stops it


CCL = "sensor.bms_max_charge_current"


async def _setup_with_ccl(hass: HomeAssistant, ccl: str | list[str]) -> MockConfigEntry:
    data = entry_data()
    data["entities"]["charge_current_limit"] = ccl
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.parametrize("stored", [CCL, [CCL]])  # a single string before 2026.12.15
async def test_charge_until_full_switches_itself_off(
    hass: HomeAssistant, freezer, writes, stored
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="100")
    hass.states.async_set(CCL, "20", {"unit_of_measurement": "A"})
    entry = await _setup_with_ccl(hass, stored)
    c = entry.runtime_data
    switch = er.async_get(hass).async_get_entity_id(
        "switch", DOMAIN, f"{entry.entry_id}_charge_until_full"
    )
    assert hass.states.get(switch).state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    await c.async_set_mode("force_charge")
    c.settings_manager.update({"simulation": False})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert c.data.decision.action == "charge"  # 100 %, but the BMS still accepts 20 A
    assert writes[-1].data["value"] >= 8000

    for _ in range(5):  # 0 A must last 2 minutes
        freezer.tick(30)
        set_states(hass, soc="100", ram="8000")
        hass.states.async_set(CCL, "0", {"unit_of_measurement": "A"}, force_update=True)
        await c.async_refresh()
        await hass.async_block_till_done()
    assert c.settings.charge_until_full is False
    assert c.settings.control_mode == "auto"
    assert hass.states.get(switch).state == "off"
    assert c.snapshot_dict()["full_charge"]["last_full"] is not None
    # charging started at 100 %: the start of the last phase was not seen, nothing learned
    assert "full_charge_taper_min" not in c.settings_manager.runtime
    assert c.snapshot_dict()["full_charge"]["taper_quarters"] == 4
    assert writes[-1].data["value"] == -30
    assert c.settings.max_charge_soc == 95.0


async def test_household_use_is_learned_and_can_be_reset(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    hass.states.async_set("sensor.battery_power", "-500", {"unit_of_measurement": "W"})
    data = entry_data()
    data["entities"]["battery_power"] = "sensor.battery_power"
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    c = entry.runtime_data
    for _ in range(31):  # one quarter of updates every 30 s
        freezer.tick(30)
        await c.async_refresh()
    learned = c.consumption.profile.learned_quarters("weekday")
    assert learned == 1  # 350 W grid + 1200 W sun + ~474 W from the battery
    summary = c.snapshot_dict()["consumption"]
    assert summary["ready"] == {"weekday": False, "weekend": False}
    button = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{entry.entry_id}_reset_consumption"
    )
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert c.consumption.profile.learned_quarters("weekday") == 0


async def _charge_until_full(hass, c, freezer, steps):
    """Run (soc, ccl, ok-to-charge) steps of 30 s through the coordinator."""
    for soc, ccl, charging in steps:
        c.last_action = Action.CHARGE if charging else Action.IDLE
        set_states(hass, soc=soc)
        hass.states.async_set(CCL, ccl, {"unit_of_measurement": "A"}, force_update=True)
        await c.async_refresh()
        await hass.async_block_till_done()
        freezer.tick(30)


@pytest.mark.parametrize(
    ("steps", "learned"),
    [
        # from 99 % to 100 %, 30 s at 20 A, then 0 A until full
        ([("99", "20", True), ("100", "20", True)] + [("100", "0", True)] * 5, [2.5]),
        # a pause at 100 % discards the phase: only the resumed tail would be measured
        (
            [("99", "20", True), ("100", "20", True), ("100", "20", False)]
            + [("100", "0", True)] * 5,
            None,
        ),
    ],
)
async def test_last_phase_is_only_learned_from_its_start(
    hass: HomeAssistant, freezer, steps, learned
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="99")
    hass.states.async_set(CCL, "20", {"unit_of_measurement": "A"})
    entry = await _setup_with_ccl(hass, [CCL])
    c = entry.runtime_data
    c.settings_manager.update({"charge_until_full": True})
    await _charge_until_full(hass, c, freezer, steps)
    assert c.settings_manager.runtime.get("full_charge_taper_min") == learned


async def test_snapshot_follows_renamed_sensors(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = MockConfigEntry(
        domain=DOMAIN, title="Home", data=entry_data(), version=1, minor_version=1
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    old = entry.runtime_data.snapshot_dict()["sensors"]["current_buy_price"]
    assert reg.async_get(old).unique_id == f"{entry.entry_id}_current_buy_price"
    reg.async_update_entity(old, new_entity_id="sensor.my_price")
    await hass.async_block_till_done()
    sensors = entry.runtime_data.snapshot_dict()["sensors"]
    assert sensors["current_buy_price"] == "sensor.my_price"
    assert "simulation" not in sensors  # sensors only


@pytest.mark.parametrize("second", ["80", "unavailable"])
async def test_discharge_current_limits_add_up(hass: HomeAssistant, freezer, second) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    hass.states.async_set("sensor.dcl_1", "100", {"unit_of_measurement": "A"})
    hass.states.async_set("sensor.dcl_2", second, {"unit_of_measurement": "A"})
    data = entry_data()
    data["entities"]["discharge_current_limit"] = ["sensor.dcl_1", "sensor.dcl_2"]
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    readings = entry.runtime_data.snapshot_dict()["readings"]
    # A partial sum would be misleading, so an unknown battery hides the total.
    assert readings["dcl_a"] == (180 if second == "80" else None)


async def test_single_stored_discharge_limit_still_works(hass: HomeAssistant, freezer) -> None:
    """Before 2026.12.16 this was one sensor, stored as a string."""
    freezer.move_to(NOW)
    set_states(hass)
    hass.states.async_set("sensor.dcl_1", "100", {"unit_of_measurement": "A"})
    data = entry_data()
    data["entities"]["discharge_current_limit"] = "sensor.dcl_1"
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.snapshot_dict()["readings"]["dcl_a"] == 100


async def test_bms_charge_limit_reaches_the_plan(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    hass.states.async_set(CCL, "40", {"unit_of_measurement": "A"})
    hass.states.async_set("sensor.battery_voltage", "50", {"unit_of_measurement": "V"})
    data = entry_data()
    data["entities"]["charge_current_limit"] = [CCL]
    data["entities"]["battery_voltage"] = "sensor.battery_voltage"
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    c = entry.runtime_data
    assert c._bms_charge_w(c.data.now) == 2000  # 40 A x 50 V
    assert "bms_charge_limit" in c.data.plan.notes  # below 8000 W - 1000 W house
    freezer.tick(c.settings.max_sensor_age_s + 1)
    set_states(hass)  # the battery sensors are not updated: stale
    await c.async_refresh()
    assert c._bms_charge_w(c.data.now) is None
    assert "bms_charge_limit" not in c.data.plan.notes


async def test_stale_charge_current_limit_keeps_the_normal_limit(
    hass: HomeAssistant, freezer
) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="96")
    hass.states.async_set(CCL, "20", {"unit_of_measurement": "A"})
    entry = await _setup_with_ccl(hass, [CCL])
    c = entry.runtime_data
    c.settings_manager.update({"charge_until_full": True})
    await c.async_refresh()
    assert c.data.full_charge == "active"
    freezer.tick(301)
    set_states(hass, soc="96.1")
    await c.async_refresh()
    assert c.data.full_charge == "unavailable"
    assert c.settings.charge_until_full is True


async def test_charge_until_full_needs_the_sensor(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    switch = er.async_get(hass).async_get_entity_id(
        "switch", DOMAIN, f"{entry.entry_id}_charge_until_full"
    )
    assert hass.states.get(switch).state == "unavailable"
    assert entry.runtime_data.snapshot_dict()["full_charge"]["available"] is False


async def test_planned_versus_actual_is_recorded(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass, soc="40")
    entry = await setup_entry(hass)
    c = entry.runtime_data
    for _ in range(32):  # a little more than one quarter, every 30 s
        freezer.tick(30)
        await c.async_refresh()
    connection = MagicMock()
    ws_review(hass, connection, {"id": 1, "type": f"{DOMAIN}/review", "entry_id": entry.entry_id})
    connection.send_result.assert_called_once()
    today = connection.send_result.call_args.args[1]["today"]
    assert today["summary"]["quarters"] == 1
    first = today["records"][0]
    assert first["simulated"] is True and first["causes"] == ["simulation"]
    assert first["planned_action"] in {"charge", "sell", "idle"}
    assert first["soc_start"] == 40.0
    assert len(today["records"]) == 2  # the finished quarter and the running one


async def test_history_from_before_savings_is_kept_without_savings(
    hass: HomeAssistant, freezer, hass_storage
) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = MockConfigEntry(
        domain=DOMAIN, title="Home", data=entry_data(), version=1, minor_version=1
    )
    old_day = {"grid_import_kwh": 5.0, "import_cost_eur": 1.25}
    hass_storage[f"{DOMAIN}.{entry.entry_id}.history"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}.history",
        "data": {"days": {"2026-12-01": old_day}, "meters": {"import": 100.0}},
    }
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    history = entry.runtime_data.snapshot_dict()["history"]
    assert history["days"]["2026-12-01"]["grid_import_kwh"] == 5.0
    assert "2026-12-01" not in history["savings"]  # not invented for old days


async def _planned_full(hass: HomeAssistant, freezer, method: str = "temporary"):
    """A full battery in a manually planned charge quarter; the house uses 1200 W."""
    freezer.move_to(NOW)
    set_states(hass, soc="96")
    power = {"unit_of_measurement": "W", "device_class": "power"}
    hass.states.async_set(GRID, "-50", power)
    hass.states.async_set(BATTERY_POWER, "-1250", power)
    data = entry_data(method=method)
    data["entities"]["battery_power"] = BATTERY_POWER
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    c = entry.runtime_data
    key = next(slot_key(s.start) for s in c.data.plan.slots if s.start <= c.data.now < s.end)
    c.settings_manager.set_override(key, "charge")
    return entry, c


async def test_full_battery_is_held_and_released(hass: HomeAssistant, freezer, writes) -> None:
    entry, c = await _planned_full(hass, freezer)
    await c.async_refresh()
    assert c.data.decision.hold and writes == []  # simulation: only shown
    c.settings_manager.update({"simulation": False})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert writes[-1].data == {"entity_id": RAM, "value": 1200}
    assert c.actuator.state.active  # refreshed, so the GX does not clear it
    # an old measurement must not steer the setpoint
    freezer.tick(400)
    hass.states.async_set(SOC, "96.1", {"unit_of_measurement": "%", "device_class": "battery"})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert not c.data.decision.hold and writes[-1].data["value"] == -30
    count = len(writes)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert all(w.data["value"] == -30 for w in writes[count:])


async def test_permanent_setpoint_is_not_rewritten_for_small_changes(
    hass: HomeAssistant, freezer, writes
) -> None:
    _, c = await _planned_full(hass, freezer, "permanent")
    c.settings_manager.update({"simulation": False})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert writes[-1].data == {"entity_id": PERMANENT, "value": 1200}
    count = len(writes)
    c.actuator.state.last_write -= 120
    hass.states.async_set(PERMANENT, "1200", {"unit_of_measurement": "W"})
    hass.states.async_set(GRID, "150", {"unit_of_measurement": "W", "device_class": "power"})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert c.data.decision.setpoint_w == 1400 and len(writes) == count
    await c._on_refresh_tick(c.data.now)  # the refresh timer must not bypass this
    assert len(writes) == count


async def _price_case(hass: HomeAssistant, freezer, change, **settings):
    """An installation after net metering, with every price item passed to ``change``."""
    freezer.move_to(NOW)
    set_states(hass)
    attrs = zonneplan_state()["attributes"]
    good = {**attrs, "forecast": [dict(i) for i in attrs["forecast"]]}
    bad = {**attrs, "forecast": [change(dict(i)) for i in attrs["forecast"]]}
    hass.states.async_set(PRICE, "0.25", bad)
    entry = await setup_entry(hass)
    tariff = {"netting_enabled": False, **settings.pop("tariff", {})}
    entry.runtime_data.settings_manager.update({"tariff": tariff, **settings})
    await entry.runtime_data.async_refresh()
    return entry, good, bad


def _no_return(item):
    item.pop("return_price", None)
    return item


def _notice(hass: HomeAssistant, entry: MockConfigEntry, code: str):
    return ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_{code}")


async def test_missing_feed_in_price_notice_comes_after_an_hour_and_goes(
    hass: HomeAssistant, freezer
) -> None:
    entry, good, bad = await _price_case(hass, freezer, _no_return)
    c = entry.runtime_data
    freezer.tick(59 * 60)
    await c.async_refresh()
    assert _notice(hass, entry, "sell_price_missing") is None
    freezer.tick(60)
    await c.async_refresh()
    issue = _notice(hass, entry, "sell_price_missing")
    assert issue and issue.severity is ir.IssueSeverity.WARNING
    assert _notice(hass, entry, "zonneplan_outdated") is None

    # A short outage of all prices says nothing, and a reload keeps an ignored notice.
    hass.states.async_set(PRICE, "unavailable", {})
    await c.async_refresh()
    assert _notice(hass, entry, "sell_price_missing")
    ir.async_ignore_issue(hass, DOMAIN, issue.issue_id, True)
    hass.states.async_set(PRICE, "0.25", bad)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _notice(hass, entry, "sell_price_missing").dismissed_version

    # Fixed: also removed when it dates from before the reload.
    hass.states.async_set(PRICE, "0.25", good)
    await entry.runtime_data.async_refresh()
    assert _notice(hass, entry, "sell_price_missing") is None


async def test_a_short_gap_in_feed_in_prices_restarts_the_wait(
    hass: HomeAssistant, freezer
) -> None:
    entry, good, bad = await _price_case(hass, freezer, _no_return)
    c = entry.runtime_data
    for minutes, attrs in ((50, good), (5, bad), (50, bad)):
        freezer.tick(minutes * 60)
        hass.states.async_set(PRICE, "0.25", attrs)
        await c.async_refresh()
        assert _notice(hass, entry, "sell_price_missing") is None


@pytest.mark.parametrize(
    "settings",
    [
        {"tariff": {"netting_enabled": True}},
        {"auto_sell": False},
        {"market_trading": False},
        {"strategy": "max_self_consumption"},
        {"tariff": {"sell_model": "market"}},
    ],
)
async def test_no_feed_in_notice_when_the_price_is_not_needed(
    hass: HomeAssistant, freezer, settings
) -> None:
    entry, _, _ = await _price_case(hass, freezer, _no_return, **settings)
    for _ in range(2):
        freezer.tick(2 * 3600)
        await entry.runtime_data.async_refresh()
    assert _notice(hass, entry, "sell_price_missing") is None


async def test_outdated_zonneplan_notice(hass: HomeAssistant, freezer, monkeypatch) -> None:
    """Shown at once, also without automatic selling, and gone after the update."""
    start = datetime(2026, 12, 8, tzinfo=UTC)
    monkeypatch.setattr("custom_components.victron_smart_ess.providers.zonneplan.TERMS_2027", start)

    def old_formula(item):
        excl = item["price_tax_excluded"]["amount"] / 1e7
        item["return_price"] = (excl - 0.02) / 1.21 + 0.02
        return item

    def new_formula(item):
        return {**item, "return_price": 0.05, "return_price_base": 0.05}

    entry, _, bad = await _price_case(hass, freezer, old_formula, auto_sell=False)
    c = entry.runtime_data
    issue = _notice(hass, entry, "zonneplan_outdated")
    assert issue and issue.severity is ir.IssueSeverity.WARNING
    c.settings_manager.update({"auto_sell": True})
    freezer.tick(2 * 3600)
    await c.async_refresh()
    assert _notice(hass, entry, "zonneplan_outdated")
    assert _notice(hass, entry, "sell_price_missing") is None  # one notice per cause

    c.settings_manager.update({"tariff": {"netting_enabled": True}})
    await c.async_refresh()
    assert _notice(hass, entry, "zonneplan_outdated") is None  # netting: price not needed
    c.settings_manager.update({"tariff": {"netting_enabled": False}})
    await c.async_refresh()
    assert _notice(hass, entry, "zonneplan_outdated")
    fixed = {**bad, "forecast": [new_formula(i) for i in bad["forecast"]]}
    hass.states.async_set(PRICE, "0.25", fixed)
    await c.async_refresh()
    assert _notice(hass, entry, "zonneplan_outdated") is None


FLOOR = "sensor.garage_gx_device_active_soc_limit"
BL_STATE = "sensor.garage_victron_venus_ess_batterylife_state"


async def _floor_case(
    hass: HomeAssistant, freezer, soc: str, limit: str, state: str
) -> MockConfigEntry:
    freezer.move_to(NOW)
    set_states(hass, soc=soc)
    hass.states.async_set(FLOOR, limit, {"unit_of_measurement": "%"})
    hass.states.async_set(BL_STATE, state)
    data = entry_data()
    data["entities"].update({"active_soc_limit": FLOOR, "battery_life_state": BL_STATE})
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=data, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_battery_life_is_shown_and_never_written(
    hass: HomeAssistant, freezer, writes
) -> None:
    entry = await _floor_case(
        hass, freezer, "36", "45.0", "soc_below_battery_life_dynamic_soc_limit"
    )
    c = entry.runtime_data
    assert c.snapshot_dict()["discharge_floor"] == {
        "status": "blocked",
        "blocked": True,
        "battery_life": True,
        "limit_soc": 45.0,
        "resume_soc": 48.0,
    }
    hass.states.async_set(BL_STATE, "recharge")
    c.settings_manager.update({"simulation": False})
    await c.async_refresh()
    await hass.async_block_till_done()
    assert c.snapshot_dict()["discharge_floor"]["status"] == "recharge"
    assert {w.data["entity_id"] for w in writes} <= {RAM}

    # Connection lost: unknown, not the last known values.
    hass.states.async_set(BL_STATE, "unavailable")
    hass.states.async_set(FLOOR, "unavailable")
    await c.async_refresh()
    floor = c.snapshot_dict()["discharge_floor"]
    assert (floor["status"], floor["blocked"], floor["limit_soc"]) == ("unknown", False, None)


async def test_no_battery_life_entities_changes_nothing(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    entry = await setup_entry(hass)
    floor = entry.runtime_data.snapshot_dict()["discharge_floor"]
    assert (floor["status"], floor["blocked"], floor["limit_soc"]) == ("unknown", False, None)


@pytest.mark.parametrize(("limit", "action"), [("20", "sell"), ("75", "idle"), ("unknown", "sell")])
async def test_nothing_is_sold_below_the_active_limit(
    hass: HomeAssistant, freezer, writes, limit: str, action: str
) -> None:
    entry = await _floor_case(hass, freezer, "70", limit, "self_consumption")
    c = entry.runtime_data
    before = c.settings.to_dict()
    await c.async_set_mode("force_sell")
    await c.async_refresh()
    assert c.data.decision.action == action
    await hass.async_block_till_done()
    # Nothing to sell: the forced mode ends, as at the user's own minimum.
    assert str(c.settings.control_mode) == ("auto" if action == "idle" else "force_sell")
    assert c.settings.min_sell_soc == before["min_sell_soc"]  # the user's setting stays
