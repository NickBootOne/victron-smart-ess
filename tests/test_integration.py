"""Home Assistant integration tests: setup, entities, simulation, control, unload."""

from __future__ import annotations

import pytest

pytest.importorskip("fcntl", reason="Home Assistant test harness needs a POSIX system (runs in CI)")

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.victron_smart_ess.const import DOMAIN
from custom_components.victron_smart_ess.diagnostics import async_get_config_entry_diagnostics

from .conftest import RAM, SOC, entry_data, set_states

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
