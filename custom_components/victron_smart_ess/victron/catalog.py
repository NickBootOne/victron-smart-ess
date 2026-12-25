"""Catalog of the entity roles Victron Smart ESS understands.

Every role describes what the entity is for, which domain/unit is expected, whether it is
required, whether it is written to, and which feature is lost without it. The config flow
uses this to filter selectors, auto-detect entities and explain each field. Texts are in
``strings.json`` (``data_description``) keyed by the role key.

Detection hints are *translation keys* of the official Victron GX integration
(``victron_gx``, verified against Home Assistant core 2026.12) plus entity-ID fragments
as fallback. These are hints only: the user always confirms the selection.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class EntityRole:
    key: str
    domains: tuple[str, ...]
    units: tuple[str, ...] = ()
    device_classes: tuple[str, ...] = ()
    required: bool = False
    writable: bool = False
    multiple: bool = False
    example: str = ""
    feature: str = ""  # feature that is disabled when missing
    translation_keys: tuple[str, ...] = ()
    id_hints: tuple[str, ...] = ()
    platforms: tuple[str, ...] = ("victron_gx", "victron_mqtt", "victron")
    group: str = "victron"


POWER_UNITS = ("W", "kW")
PCT = ("%",)
ENERGY_UNITS = ("kWh", "Wh", "MWh")

ROLES: tuple[EntityRole, ...] = (
    EntityRole(
        "battery_soc",
        ("sensor",),
        PCT,
        ("battery",),
        required=True,
        example="sensor.gx_device_dc_battery_charge",
        feature="all",
        translation_keys=("system_dc_battery_soc", "battery_soc"),
        id_hints=("dc_battery_charge", "battery_soc", "state_of_charge"),
    ),
    EntityRole(
        "grid_setpoint_temporary",
        ("number",),
        ("W",),
        writable=True,
        example="number.gx_device_ac_grid_setpoint",
        feature="control_temporary",
        translation_keys=("hub4_ac_grid_setpoint",),
        id_hints=("ac_grid_setpoint",),
        group="control",
    ),
    EntityRole(
        "grid_setpoint_permanent",
        ("number",),
        ("W",),
        writable=True,
        example="number.gx_device_ac_power_setpoint",
        feature="control_permanent",
        translation_keys=("system_ac_power_set_point",),
        id_hints=("ac_power_setpoint", "grid_setpoint"),
        group="control",
    ),
    EntityRole(
        "dess_mode",
        ("select", "sensor"),
        example="select.gx_device_dess_mode",
        feature="dess_conflict_check",
        translation_keys=("system_settings_dess_mode",),
        id_hints=("dess_mode",),
        group="control",
    ),
    EntityRole(
        "ess_mode",
        ("select", "sensor"),
        example="select.gx_device_ess_mode",
        feature="ess_mode_display",
        # The user-facing ESS mode, not "ESS mode (Hub4)" (system_ess_mode), which only
        # shows phase compensation / external control.
        translation_keys=("system_ess_batterylife_state", "multi_ess_mode"),
        id_hints=("ess_mode",),
        group="control",
    ),
    EntityRole(
        "active_soc_limit",
        ("sensor", "number"),
        PCT,
        example="sensor.gx_device_active_soc_limit",
        feature="battery_life_display",
        translation_keys=("system_control_active_soc_limit",),
        id_hints=("active_soc_limit",),
        group="control",
    ),
    EntityRole(
        "battery_life_state",
        ("sensor",),
        example="sensor.gx_device_ess_batterylife_state",
        feature="battery_life_display",
        # The state, not the ESS mode select (system_ess_batterylife_state).
        translation_keys=("system_ess_batterylife_state_sensor",),
        id_hints=("batterylife_state",),
        group="control",
    ),
    EntityRole(
        "max_feed_in",
        ("number", "sensor"),
        ("W",),
        example="number.gx_device_ess_maximum_feed_in",
        feature="feed_in_limit_display",
        translation_keys=("system_ess_max_feed_in_power",),
        id_hints=("max_feed_in", "maximum_feed_in"),
        group="control",
    ),
    EntityRole(
        "max_discharge",
        ("number", "sensor"),
        ("W",),
        example="number.gx_device_maximum_discharge_power",
        feature="discharge_limit_display",
        translation_keys=("hub4_max_discharge_power",),
        id_hints=("maximum_discharge_power", "max_discharge_power"),
        group="control",
    ),
    EntityRole(
        "battery_power",
        ("sensor",),
        POWER_UNITS,
        ("power",),
        example="sensor.gx_device_dc_battery_power",
        feature="battery_power_history",
        translation_keys=("system_dc_battery_power", "battery_power"),
        id_hints=("dc_battery_power", "battery_power"),
    ),
    EntityRole(
        "grid_power",
        ("sensor",),
        POWER_UNITS,
        ("power",),
        example="sensor.3_fase_meter_meterkast_power",
        feature="grid_monitoring",
        translation_keys=("grid_power",),
        id_hints=("grid_power",),
        platforms=(),
    ),
    EntityRole(
        "pv_power",
        ("sensor",),
        POWER_UNITS,
        ("power",),
        example="sensor.kwh_meter_pv_huawei_vermogen",
        feature="pv_display",
        translation_keys=("system_dc_pv_power", "inverter_pv_power_total"),
        id_hints=("pv_power",),
        platforms=(),
    ),
    EntityRole(
        "solar_forecast_today",
        ("sensor",),
        ENERGY_UNITS,
        ("energy",),
        example="sensor.energy_production_today",
        feature="solar_charging",
        # Forecast.Solar and Solcast (hints only; the user confirms).
        translation_keys=("energy_production_today", "total_kwh_forecast_today"),
        id_hints=("energy_production_today", "forecast_today"),
        platforms=("forecast_solar", "solcast_solar"),
        group="solar",
    ),
    EntityRole(
        "solar_forecast_tomorrow",
        ("sensor",),
        ENERGY_UNITS,
        ("energy",),
        example="sensor.energy_production_tomorrow",
        feature="solar_charging",
        translation_keys=("energy_production_tomorrow", "total_kwh_forecast_tomorrow"),
        id_hints=("energy_production_tomorrow", "forecast_tomorrow"),
        platforms=("forecast_solar", "solcast_solar"),
        group="solar",
    ),
    EntityRole(
        "battery_soc_individual",
        ("sensor",),
        PCT,
        ("battery",),
        multiple=True,
        example="sensor.battery_1_state_of_charge",
        feature="individual_battery_protection",
        platforms=(),
        group="battery",
    ),
    EntityRole(
        "charge_current_limit",
        ("sensor",),
        ("A",),
        ("current",),
        multiple=True,
        example="sensor.battery_charge_current_limit_ccl",
        feature="charge_until_full",
        translation_keys=("battery_max_charge_current",),
        group="battery",
    ),
    EntityRole(
        "discharge_current_limit",
        ("sensor",),
        ("A",),
        ("current",),
        multiple=True,
        example="sensor.battery_discharge_current_limit_dcl",
        feature="bms_limit_display",
        translation_keys=("battery_max_discharge_current",),
        group="battery",
    ),
    EntityRole(
        "battery_voltage",
        ("sensor",),
        ("V",),
        ("voltage",),
        example="sensor.gx_device_dc_battery_voltage",
        feature="bms_limit_display",
        translation_keys=("system_dc_battery_voltage",),
        group="battery",
    ),
    EntityRole(
        "battery_temperature",
        ("sensor",),
        ("°C",),
        ("temperature",),
        example="sensor.battery_temperature",
        feature="temperature_protection",
        translation_keys=("battery_temperature",),
        group="battery",
    ),
    EntityRole(
        "ev_charger_power",
        ("sensor",),
        POWER_UNITS,
        ("power",),
        example="sensor.kwh_meter_laadpaal_vermogen",
        feature="ev_display",
        platforms=(),
        group="meters",
    ),
    EntityRole(
        "grid_import_energy",
        ("sensor",),
        ("kWh", "Wh", "MWh"),
        ("energy",),
        example="sensor.grid_energy_import",
        feature="history_costs",
        translation_keys=("grid_energy_forward",),
        platforms=(),
        group="meters",
    ),
    EntityRole(
        "grid_export_energy",
        ("sensor",),
        ("kWh", "Wh", "MWh"),
        ("energy",),
        example="sensor.grid_energy_export",
        feature="history_revenue",
        translation_keys=("grid_energy_reverse",),
        platforms=(),
        group="meters",
    ),
)

ROLE_BY_KEY: dict[str, EntityRole] = {r.key: r for r in ROLES}
WRITABLE_ROLES: tuple[str, ...] = tuple(r.key for r in ROLES if r.writable)


@dataclass(slots=True)
class Candidate:
    entity_id: str
    platform: str = ""
    translation_key: str | None = None
    unit: str | None = None
    device_class: str | None = None
    score: int = 0
    extra: dict[str, str] = field(default_factory=dict)


def match_score(role: EntityRole, cand: Candidate) -> int:
    """Return a detection score (0 = no match). Pure helper used by the config flow."""
    domain = cand.entity_id.split(".", 1)[0]
    if domain not in role.domains:
        return 0
    score = 0
    if cand.translation_key and cand.translation_key in role.translation_keys:
        # Earlier keys are preferred when several entities match.
        score += 100 - 10 * role.translation_keys.index(cand.translation_key)
        if role.platforms and cand.platform in role.platforms:
            score += 20
    object_id = cand.entity_id.split(".", 1)[1]
    if any(hint in object_id for hint in role.id_hints):
        score += 40
    if score == 0:
        return 0
    if role.units and cand.unit and cand.unit not in role.units:
        return 0
    return score


def validate_unit(role: EntityRole, unit: str | None) -> bool:
    if not role.units:
        return True
    return unit in role.units


def writable_conflicts(mapping: dict[str, object]) -> list[str]:
    """Roles that share the same writable entity (not allowed)."""
    seen: dict[str, str] = {}
    conflicts: list[str] = []
    for key in WRITABLE_ROLES:
        entity = mapping.get(key)
        if not entity:
            continue
        if entity in seen:
            conflicts.append(key)
        seen[str(entity)] = key
    return conflicts
