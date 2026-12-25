"""Setup wizard: help to get Zonneplan ONE, and choosing the price sensor."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("fcntl", reason="Home Assistant test harness needs a POSIX system (runs in CI)")

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.victron_smart_ess.config_flow import ZONNEPLAN_LINKS, review_markdown
from custom_components.victron_smart_ess.const import DOMAIN
from custom_components.victron_smart_ess.detection import detect_price_entity

from .conftest import PRICE, entry_data, set_states

INSTALLED = "custom_components.victron_smart_ess.detection.async_get_custom_components"
NOW = "2026-12-09T02:05:00+01:00"
ZONNEPLAN = {"name": "Home", "provider": "zonneplan"}


def add_zonneplan_one(hass: HomeAssistant, *, disabled: bool = False) -> MockConfigEntry:
    """Zonneplan ONE with its quarter-hour sensor; call ``set_states`` after this."""
    entry = MockConfigEntry(domain="zonneplan_one")
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        "sensor",
        "zonneplan_one",
        "quarter",
        suggested_object_id=PRICE.removeprefix("sensor."),
        config_entry=entry,
        disabled_by=er.RegistryEntryDisabler.USER if disabled else None,
    )
    return entry


async def start(hass: HomeAssistant, answer: dict | None = None):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert flow["type"] is FlowResultType.FORM and flow["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(flow["flow_id"], answer or ZONNEPLAN)


async def choose(hass: HomeAssistant, flow, option: str):
    return await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": option})


def default_of(flow, field: str):
    key = next(k for k in flow["data_schema"].schema if k == field)
    return None if not callable(key.default) else key.default()


async def test_help_follows_the_progress_until_the_sensor_is_there(
    hass: HomeAssistant, freezer
) -> None:
    freezer.move_to(NOW)
    with patch(INSTALLED, return_value={}):
        flow = await start(hass)
        assert flow["type"] is FlowResultType.MENU and flow["step_id"] == "zonneplan_install"
        assert flow["menu_options"] == ["zonneplan_check", "price_entity", "user"]
        assert flow["description_placeholders"] == ZONNEPLAN_LINKS
        flow = await choose(hass, flow, "zonneplan_check")
        assert flow["step_id"] == "zonneplan_install"  # nothing changed yet
    with patch(INSTALLED, return_value={"zonneplan_one": object()}):
        flow = await choose(hass, flow, "zonneplan_check")
        assert flow["step_id"] == "zonneplan_setup"
        add_zonneplan_one(hass)  # signed in, but no prices yet
        flow = await choose(hass, flow, "zonneplan_check")
        assert flow["step_id"] == "zonneplan_waiting"
        set_states(hass)
        flow = await choose(hass, flow, "zonneplan_check")
    assert flow["type"] is FlowResultType.FORM and flow["step_id"] == "price_entity"
    assert default_of(flow, "price_entity") == PRICE
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"price_entity": PRICE})
    assert flow["step_id"] == "victron"


async def test_no_help_when_zonneplan_one_is_ready(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    add_zonneplan_one(hass)
    set_states(hass)
    flow = await start(hass)
    assert flow["step_id"] == "price_entity" and default_of(flow, "price_entity") == PRICE


async def test_disabled_sensor_is_explained(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    add_zonneplan_one(hass, disabled=True)
    flow = await start(hass)
    assert flow["step_id"] == "zonneplan_waiting"


async def test_choose_a_sensor_or_another_source_from_the_help(
    hass: HomeAssistant, freezer
) -> None:
    freezer.move_to(NOW)
    set_states(hass)  # a price sensor of another platform
    hass.states.async_set("sensor.native", "0.27", {"unit_of_measurement": "EUR/kWh"})
    with patch(INSTALLED, return_value={}):
        flow = await start(hass)
        flow = await choose(hass, flow, "user")
        assert flow["step_id"] == "user" and default_of(flow, "name") == "Home"
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], ZONNEPLAN)
        flow = await choose(hass, flow, "price_entity")
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"price_entity": "sensor.native"}
    )
    assert flow["errors"] == {"price_entity": "no_price_data"}
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"price_entity": PRICE})
    assert flow["step_id"] == "victron"


async def test_other_sources_skip_the_zonneplan_help(hass: HomeAssistant) -> None:
    flow = await start(hass, {"name": "Home", "provider": "epex_spot"})
    assert flow["type"] is FlowResultType.FORM and flow["step_id"] == "price_entity"
    assert default_of(flow, "price_entity") is None


async def test_options_only_help_when_zonneplan_does_not_work(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    set_states(hass)
    hass.states.async_set("sensor.native", "0.27", {"unit_of_measurement": "EUR/kWh"})
    entry = MockConfigEntry(domain=DOMAIN, data=entry_data(), version=1, minor_version=1)
    entry.add_to_hass(hass)
    options = hass.config_entries.options
    # An installation that works sees nothing new, whatever integration supplies the sensor.
    flow = await options.async_init(entry.entry_id)
    flow = await options.async_configure(
        flow["flow_id"], {"provider": "zonneplan", "price_entity": PRICE}
    )
    assert flow["step_id"] == "victron"
    options.async_abort(flow["flow_id"])
    with patch(INSTALLED, return_value={}):
        flow = await options.async_init(entry.entry_id)
        flow = await options.async_configure(
            flow["flow_id"], {"provider": "zonneplan", "price_entity": "sensor.native"}
        )
        assert flow["step_id"] == "zonneplan_install"
        assert flow["menu_options"] == ["zonneplan_check", "init"]
    hass.states.async_remove(PRICE)
    add_zonneplan_one(hass)
    set_states(hass)
    flow = await options.async_configure(flow["flow_id"], {"next_step_id": "zonneplan_check"})
    assert flow["step_id"] == "init" and default_of(flow, "price_entity") == PRICE


async def test_gas_and_cost_forecasts_are_not_a_price_sensor(hass: HomeAssistant, freezer) -> None:
    freezer.move_to(NOW)
    registry = er.async_get(hass)
    for name, unit in (("gas_quarter", "€/m³"), ("costs_quarter", "EUR")):
        entity = registry.async_get_or_create(
            "sensor", "zonneplan_one", name, suggested_object_id=name
        )
        hass.states.async_set(
            entity.entity_id, "1", {"forecast": [{}], "unit_of_measurement": unit}
        )
    assert detect_price_entity(hass) == (None, None)
    add_zonneplan_one(hass)
    set_states(hass)
    assert detect_price_entity(hass) == ("zonneplan", PRICE)


@pytest.mark.parametrize("language", ["en", "nl"])
def test_help_texts_only_use_known_links(language: str) -> None:
    root = Path(__file__).parents[1] / "custom_components" / DOMAIN / "translations"
    texts = json.loads((root / f"{language}.json").read_text(encoding="utf-8"))
    for flow in ("config", "options"):
        for step in ("zonneplan_install", "zonneplan_setup", "zonneplan_waiting"):
            assert "https://" in texts[flow]["step"][step]["description"].format(**ZONNEPLAN_LINKS)


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("en", ("| | Role |", "Price entity", "required, missing", "ok (writable)")),
        ("nl", ("| | Functie |", "Prijsentiteit", "verplicht, ontbreekt", "in orde (schrijfbaar)")),
    ],
)
async def test_review_table_is_translated(
    hass: HomeAssistant, freezer, language: str, expected: tuple[str, ...]
) -> None:
    freezer.move_to(NOW)
    hass.config.language = language
    set_states(hass)
    data = entry_data()
    del data["entities"]["battery_soc"]
    table = await review_markdown(hass, data)
    for text in expected:
        assert text in table
    for key in ("battery_soc", "grid_setpoint_temporary", "price_entity"):
        assert f"| {key} |" not in table  # names, not keys


def suggested(flow, field: str):
    key = next(k for k in flow["data_schema"].schema if k == field)
    return key.description["suggested_value"]


async def test_options_suggest_the_battery_life_entities(hass: HomeAssistant, freezer) -> None:
    """Existing installations get the later roles filled in, but nothing else."""
    freezer.move_to(NOW)
    set_states(hass)
    registry = er.async_get(hass)
    ids = {}
    for role, key, unit in (
        ("active_soc_limit", "system_control_active_soc_limit", "%"),
        ("battery_life_state", "system_ess_batterylife_state_sensor", None),
        ("battery_voltage", "system_dc_battery_voltage", "V"),
        ("max_feed_in", "system_ess_max_feed_in_power", "W"),
    ):
        entity = registry.async_get_or_create(
            "sensor", "victron_gx", key, translation_key=key, unit_of_measurement=unit
        )
        ids[role] = entity.entity_id
    entry = MockConfigEntry(domain=DOMAIN, data=entry_data(), version=1, minor_version=1)
    entry.add_to_hass(hass)
    options = hass.config_entries.options
    flow = await options.async_init(entry.entry_id)
    flow = await options.async_configure(
        flow["flow_id"], {"provider": "zonneplan", "price_entity": PRICE}
    )
    assert flow["step_id"] == "victron"
    assert suggested(flow, "active_soc_limit") == ids["active_soc_limit"]
    assert suggested(flow, "battery_life_state") == ids["battery_life_state"]
    assert suggested(flow, "max_feed_in") is None  # left empty by the user
