"""Coordinator: reads Home Assistant states, runs the engine, applies safety and actuates.

Contains orchestration only. Trading math lives in ``engine/``; safety rules in ``safety/``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CONTROL_METHOD,
    CONF_ENTITIES,
    CONF_LIMITS,
    CONF_PRICE_ENTITY,
    CONF_PROVIDER,
    CONF_PROVIDER_OPTIONS,
    CONF_SELL_PRICE_ENTITY,
    CONTROL_PERMANENT,
    CONTROL_TEMPORARY,
    DOMAIN,
    PERMANENT_HOLD_DEADBAND_W,
    UPDATE_INTERVAL_S,
    VERSION,
)
from .engine.consumption import house_load_w
from .engine.decision import Decision, DecisionInput, decide
from .engine.discharge_floor import DischargeFloor, evaluate_floor, with_floor
from .engine.full_charge import (
    TOP_SOC,
    FullChargeStatus,
    evaluate_full_charge,
    remember_taper,
    taper_quarters,
)
from .engine.models import Action, Plan
from .engine.planner import SELLING_STRATEGIES, PlanInput, build_plan, house_floor, slot_key
from .engine.settings import ControlMode, InstallationLimits, Settings
from .engine.tariff import apply_tariff
from .notifications import Notifier
from .providers import merge_sell_prices, parse_prices
from .providers.solar import parse_solar_kwh
from .safety.checks import Reading, SafetyInput, SafetyResult, Severity, evaluate
from .storage.consumption import ConsumptionTracker
from .storage.history import HistoryTracker, Sample
from .storage.review import ReviewTracker
from .storage.settings import SettingsManager, SettingsValidationError
from .victron.actuator import SetpointActuator
from .victron.catalog import ROLES

_LOGGER = logging.getLogger(__name__)

UNAVAILABLE = ("unavailable", "unknown", "none", "")
POWER_FACTORS = {"W": 1.0, "kW": 1000.0, "MW": 1_000_000.0}
ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}

type VictronSmartEssConfigEntry = ConfigEntry[VictronSmartEssCoordinator]


@dataclass(slots=True)
class Snapshot:
    """Everything entities and the card need, computed once per update."""

    now: datetime
    plan: Plan | None
    decision: Decision
    safety: SafetyResult
    readings: dict[str, Any]
    prices: dict[str, Any]
    executed: dict[str, str] = field(default_factory=dict)
    full_charge: FullChargeStatus = FullChargeStatus.OFF
    discharge_floor: DischargeFloor = field(default_factory=DischargeFloor)


def limits_from_entry(entry: ConfigEntry) -> InstallationLimits:
    data = {**entry.data, **entry.options}
    raw = data.get(CONF_LIMITS) or {}
    return InstallationLimits(
        battery_capacity_kwh=float(raw.get("battery_capacity_kwh", 0) or 0),
        max_charge_power_w=int(raw.get("max_charge_power_w", 0) or 0),
        max_discharge_power_w=int(raw.get("max_discharge_power_w", 0) or 0),
        max_grid_import_w=int(raw.get("max_grid_import_w", 0) or 0),
        max_grid_export_w=int(raw.get("max_grid_export_w", 0) or 0),
        confirmed=bool(raw.get("confirmed", False)),
    )


ISSUE_CODES = (
    "dess_active",
    "setpoint_not_restored",
    "write_failures",
    "readback_mismatch",
    "setpoint_entity_unavailable",
    "price_entity_missing",
    "entities_missing",
    "zonneplan_outdated",
    "sell_price_missing",
)
WARNING_ISSUES = {"entities_missing", "zonneplan_outdated", "sell_price_missing"}
# Feed-in prices must be missing for this long before a repair notice appears.
SELL_PRICE_MISSING_AFTER = timedelta(hours=1)
PRICING_DOCS = (
    "https://github.com/NickBootOne/victron-smart-ess/blob/main/docs/zonneplan-pricing.md"
)


class VictronSmartEssCoordinator(DataUpdateCoordinator[Snapshot]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_S),
            always_update=True,
        )
        self.entry = entry
        config = {**entry.data, **entry.options}
        self.provider: str = config[CONF_PROVIDER]
        self.price_entity: str = config[CONF_PRICE_ENTITY]
        self.sell_price_entity: str | None = config.get(CONF_SELL_PRICE_ENTITY) or None
        self.provider_options: dict[str, Any] = dict(config.get(CONF_PROVIDER_OPTIONS) or {})
        self.entities: dict[str, Any] = dict(config.get(CONF_ENTITIES) or {})
        self.control_method: str = config.get(CONF_CONTROL_METHOD, CONTROL_TEMPORARY)
        self.limits = limits_from_entry(entry)
        self.settings_manager = SettingsManager(hass, entry.entry_id, self.limits)
        self.history = HistoryTracker(hass, entry.entry_id)
        self.consumption = ConsumptionTracker(hass, entry.entry_id)
        self.review = ReviewTracker(hass, entry.entry_id)
        setpoint_role = (
            "grid_setpoint_permanent"
            if self.control_method == CONTROL_PERMANENT
            else "grid_setpoint_temporary"
        )
        self.actuator = SetpointActuator(
            hass, self.control_method, self.entities.get(setpoint_role)
        )
        self.notifier = Notifier(hass)
        self.last_action: Action = Action.IDLE
        # Quarter in which charging towards the target started; it is finished (issue #45).
        self._charging_slot: datetime | None = None
        self.executed: dict[str, str] = {}
        self.last_error: str | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._refresh_unsub: CALLBACK_TYPE | None = None
        # Issues that may exist, also from before a reload or restart: the first update
        # removes the ones that no longer apply.
        self._issues: set[str] = set(ISSUE_CODES)
        self._no_sell_price_since: datetime | None = None
        self._shut_down = False
        self._no_charge_since: datetime | None = None  # BMS allows 0 A since
        self._top_since: datetime | None = None  # charging at the top SoC since
        # Charging below the top SoC was seen in this session, so its start is known.
        self._top_armed = False

    # ------------------------------------------------------------ lifecycle
    @property
    def settings(self) -> Settings:
        return self.settings_manager.settings

    async def async_setup(self) -> None:
        await self.settings_manager.async_load()
        await self.history.async_load()
        await self.consumption.async_load()
        await self.review.async_load()
        runtime = self.settings_manager.runtime
        try:
            self.last_action = Action(runtime.get("last_action", "idle"))
        except ValueError:
            self.last_action = Action.IDLE
        # After a restart the integration does not assume it still holds a target; the
        # first cycle re-evaluates and writes as needed (unless simulation).
        self.executed = dict(runtime.get("executed", {}))
        self._unsubs.append(self.settings_manager.add_listener(self._on_settings_changed))
        watched = [self.price_entity]
        if self.sell_price_entity:
            watched.append(self.sell_price_entity)
        self._unsubs.append(
            async_track_state_change_event(self.hass, watched, self._on_price_change)
        )
        self._unsubs.append(
            async_track_time_change(self.hass, self._on_quarter, minute=[0, 15, 30, 45], second=2)
        )
        self._schedule_refresh_timer()

    async def async_shutdown(self) -> None:
        """Integration unload: restore the normal setpoint if we were controlling."""
        if self._shut_down:
            return
        self._shut_down = True
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._refresh_unsub:
            self._refresh_unsub()
            self._refresh_unsub = None
        try:
            await self.actuator.release(self.settings.normal_setpoint_w)
        except Exception:
            _LOGGER.exception("Restoring the normal setpoint on unload failed")
        self._persist_runtime()
        await self.settings_manager.async_save()
        await self.review.async_save()
        await super().async_shutdown()

    def _schedule_refresh_timer(self) -> None:
        if self._refresh_unsub:
            self._refresh_unsub()
        interval = timedelta(seconds=max(self.settings.refresh_interval_s, 5))
        self._refresh_unsub = async_track_time_interval(self.hass, self._on_refresh_tick, interval)

    @callback
    def _on_settings_changed(self) -> None:
        self._schedule_refresh_timer()
        self.hass.async_create_task(self.async_request_refresh())

    @callback
    def _on_price_change(self, event: Event[EventStateChangedData]) -> None:
        old: State | None = event.data.get("old_state")
        new: State | None = event.data.get("new_state")
        if old is None or new is None or old.state != new.state or old.attributes != new.attributes:
            self.hass.async_create_task(self.async_request_refresh())

    @callback
    def _on_quarter(self, _now: datetime) -> None:
        self.hass.async_create_task(self.async_request_refresh())

    async def _on_refresh_tick(self, _now: datetime) -> None:
        """Keep an active RAM target alive between full updates."""
        if self.data is None or self.settings.simulation:
            return
        decision = self.data.decision
        if decision.setpoint_w is None or not decision.active:
            return
        if not self.data.safety.control_allowed:
            return
        await self.actuator.apply(
            decision.setpoint_w,
            simulation=self.settings.simulation,
            active=True,
            deadband_w=self._deadband_w(decision),
            refresh_s=self.settings.refresh_interval_s,
        )

    # --------------------------------------------------------------- inputs
    def _state(self, role: str) -> State | None:
        entity_id = self.entities.get(role)
        if not entity_id or isinstance(entity_id, list):
            return None
        return self.hass.states.get(entity_id)

    def _age(self, state: State, now: datetime) -> float:
        reported = getattr(state, "last_reported", None) or state.last_updated
        return max((now - reported).total_seconds(), 0.0)

    def _reading(
        self, state: State | None, now: datetime, factors: dict[str, float] | None = None
    ) -> Reading:
        if state is None:
            return Reading(None, None, configured=True)
        if state.state.lower() in UNAVAILABLE:
            return Reading(None, self._age(state, now))
        try:
            value = float(state.state)
        except ValueError:
            return Reading(None, self._age(state, now))
        if factors is not None:
            unit = state.attributes.get("unit_of_measurement")
            value *= factors.get(unit, 1.0) if unit else 1.0
        return Reading(value, self._age(state, now))

    def _role_reading(
        self, role: str, now: datetime, factors: dict[str, float] | None = None
    ) -> Reading:
        if not self.entities.get(role):
            return Reading(None, configured=False)
        return self._reading(self._state(role), now, factors)

    def _multi_reading(self, role: str, now: datetime) -> list[Reading]:
        ids = self.entities.get(role) or []
        if isinstance(ids, str):
            ids = [ids]
        return [self._reading(self.hass.states.get(e), now) for e in ids]

    def _current_limit(self, role: str, now: datetime) -> float | None:
        """Batteries in parallel: the limits add up, but only when all of them are known."""
        values = [r.value for r in self._multi_reading(role, now)]
        known = [v for v in values if v is not None]
        return sum(known) if known and len(known) == len(values) else None

    def _bms_charge_w(self, now: datetime) -> float | None:
        """Charge power the BMS allows now, for planning; None when unknown or stale."""
        max_age = self.settings.max_sensor_age_s
        readings = [
            *self._multi_reading("charge_current_limit", now),
            self._role_reading("battery_voltage", now),
        ]
        if not readings[0:-1] or any(
            r.value is None or r.age_s is None or r.age_s > max_age for r in readings
        ):
            return None
        *amps, volts = (r.value for r in readings)
        return sum(a for a in amps if a is not None) * (volts or 0) or None

    @property
    def charge_limit_configured(self) -> bool:
        return bool(self.entities.get("charge_current_limit"))

    def _full_charge(
        self, now: datetime, soc: Reading, individual: list[Reading]
    ) -> FullChargeStatus:
        max_age = self.settings.max_sensor_age_s
        known_soc = [r.value for r in [soc, *individual] if r.value is not None]
        state = evaluate_full_charge(
            enabled=self.settings.charge_until_full,
            soc=min(known_soc) if soc.known else None,
            current_limits=[
                None if r.age_s is None or r.age_s > max_age else r.value
                for r in self._multi_reading("charge_current_limit", now)
            ],
            charging=self.last_action is Action.CHARGE,
            zero_since=self._no_charge_since,
            now=now,
        )
        self._no_charge_since = state.zero_since
        self._measure_top(state.status, soc.value, now)
        return state.status

    def _measure_top(self, status: FullChargeStatus, soc: float | None, now: datetime) -> None:
        """Measure the last phase: from the top SoC while charging until the BMS says full.

        Only a phase whose start was seen counts: charging must have reached the top SoC
        from below in this session. Any interruption (no charging, a lower SoC, the switch
        off, a restart) discards it, so a resumed tail never teaches a too short duration.
        """
        if status is FullChargeStatus.FULL:
            return
        charging = status is FullChargeStatus.ACTIVE and self.last_action is Action.CHARGE
        if not charging or soc is None:
            self._top_since, self._top_armed = None, False
        elif soc < TOP_SOC:
            self._top_since, self._top_armed = None, True
        elif self._top_armed and self._top_since is None:
            self._top_since = now

    @property
    def _taper_minutes(self) -> list[float]:
        stored = self.settings_manager.runtime.get("full_charge_taper_min")
        return (
            [float(m) for m in stored if isinstance(m, int | float)]
            if isinstance(stored, list)
            else []
        )

    def _read_prices(self, now: datetime) -> tuple[list[Any], dict[str, Any]]:
        state = self.hass.states.get(self.price_entity)
        info: dict[str, Any] = {
            "provider": self.provider,
            "entity_id": self.price_entity,
            "errors": [],
            "warnings": [],
            "updated": None,
        }
        if state is None:
            info["errors"].append("price_entity_missing")
            return [], info
        info["updated"] = state.last_updated.isoformat()
        attrs = dict(state.attributes)
        result = parse_prices(self.provider, state.state, attrs, self.provider_options, now)
        info["errors"].extend(result.errors)
        info["warnings"].extend(sorted(set(result.warnings)))
        raw = result.prices
        if self.sell_price_entity:
            sell_state = self.hass.states.get(self.sell_price_entity)
            if sell_state is None:
                info["errors"].append("sell_price_entity_missing")
            else:
                sell_provider = self.provider_options.get("sell_provider", "generic")
                sell_result = parse_prices(
                    sell_provider,
                    sell_state.state,
                    dict(sell_state.attributes),
                    self.provider_options.get("sell_options", {}),
                    now,
                )
                raw = merge_sell_prices(raw, sell_result.prices)
        return raw, info

    def _read_solar(self, now: datetime, today: date) -> dict[date, float | None]:
        """Expected solar kWh per local date; None when configured but unknown/stale."""
        result: dict[date, float | None] = {}
        for role, day in (
            ("solar_forecast_today", today),
            ("solar_forecast_tomorrow", today + timedelta(days=1)),
        ):
            if not self.entities.get(role):
                continue
            state = self._state(role)
            result[day] = (
                None
                if state is None
                else parse_solar_kwh(
                    state.state, state.attributes.get("unit_of_measurement"), self._age(state, now)
                )
            )
        return result

    def _discharge_floor(self, now: datetime) -> DischargeFloor:
        """Victron's own minimum SoC. These change rarely, so their age says nothing: when
        the connection is lost they become unavailable, which counts as unknown."""
        state = self._state("battery_life_state")
        return evaluate_floor(
            state.state if state else None, self._role_reading("active_soc_limit", now).value
        )

    # --------------------------------------------------------------- update
    async def _async_update_data(self) -> Snapshot:
        now = dt_util.utcnow()
        tz = dt_util.get_default_time_zone()
        settings = self.settings

        raw_prices, price_info = self._read_prices(now)
        slots = apply_tariff(raw_prices, settings.tariff, tz)
        current = next((s for s in slots if s.start <= now < s.end), None)
        price_info["current_buy"] = current.buy if current else None
        price_info["current_sell"] = current.sell if current else None
        price_info["buy_basis"] = current.buy_basis if current else None
        price_info["sell_basis"] = current.sell_basis if current else None
        price_info["count"] = len(slots)

        soc = self._role_reading("battery_soc", now)
        individual = self._multi_reading("battery_soc_individual", now)
        full_charge = self._full_charge(now, soc, individual)
        temp = self._role_reading("battery_temperature", now)
        today = now.astimezone(tz).date()
        grid = self._role_reading("grid_power", now, POWER_FACTORS)

        floor = self._discharge_floor(now)
        # Victron refuses to discharge below its own limit: plan and sell accordingly.
        effective = with_floor(settings, floor)

        plan: Plan | None = None
        try:
            plan = build_plan(
                PlanInput(
                    prices=slots,
                    settings=effective,
                    limits=self.limits,
                    now=now,
                    tz=tz,
                    overrides=self.settings_manager.overrides,
                    soc=soc.value,
                    solar_kwh=self._read_solar(now, today),
                    charge_until_full=full_charge
                    in (FullChargeStatus.ACTIVE, FullChargeStatus.BMS_BLOCKED),
                    taper_quarters=taper_quarters(self._taper_minutes),
                    bms_charge_w=self._bms_charge_w(now),
                    expected_load=self.consumption.expected(_quarter_starts(now), tz),
                    charging_slot=self._charging_slot,
                )
            )
        except Exception as err:
            _LOGGER.exception("Planning failed")
            self.last_error = f"planning_failed: {err}"

        dess_state_obj = self._state("dess_mode")
        dess_state = (
            dess_state_obj.state
            if dess_state_obj is not None
            else ("unavailable" if self.entities.get("dess_mode") else None)
        )

        self.actuator.check_readback(settings.readback_tolerance_w)
        safety = evaluate(
            SafetyInput(
                soc=soc,
                individual_soc=individual,
                battery_temp=temp,
                grid_power=grid,
                current_price_available=current is not None and current.buy is not None,
                dess_state=dess_state,
                setpoint_entity_available=self.actuator.entity_available(),
                readback_mismatches=self.actuator.state.readback_mismatches,
                write_failures=self.actuator.state.write_failures,
                limits_confirmed=self.limits.confirmed,
                simulation=settings.simulation,
                release_failed=self.actuator.release_failed,
                max_sensor_age_s=settings.max_sensor_age_s,
                max_write_failures=settings.max_write_failures,
                min_temp_c=settings.battery_min_temp_c,
                max_temp_c=settings.battery_max_temp_c,
                dess_check=settings.dess_check,
            )
        )

        force_until = None
        if settings.force_until:
            try:
                force_until = datetime.fromisoformat(settings.force_until)
            except ValueError:
                force_until = None

        decision = decide(
            DecisionInput(
                plan=plan,
                settings=effective,
                limits=self.limits,
                safety=safety,
                now=now,
                soc=soc.value if safety.control_allowed or soc.known else None,
                soc_individual=[r.value for r in individual if r.value is not None],
                current_buy=price_info["current_buy"],
                last_action=self.last_action,
                force_until=force_until,
                full_charge=full_charge,
                rest_power_w=self._rest_power_w(now, grid),
            )
        )

        await self._actuate(decision, safety)
        previous_action = self.last_action
        self.last_action = decision.action if decision.action is not Action.NONE else Action.IDLE
        running = plan.slot_at(now) if plan else None
        if (
            running is not None
            and decision.action is Action.CHARGE
            and decision.controller == "victron_smart_ess"
            and running.override is None
            and "charge_target_fill" in running.reasons
        ):
            self._charging_slot = running.start
        if current is not None:
            self.executed[slot_key(current.start)] = str(decision.action)
        self._prune_executed(now)
        self._persist_runtime()

        if decision.end_force and settings.control_mode in (
            ControlMode.FORCE_CHARGE,
            ControlMode.FORCE_SELL,
        ):
            self.hass.async_create_task(self.async_set_mode(ControlMode.AUTO))
        if full_charge is FullChargeStatus.FULL:
            self._finish_full_charge(now)

        readings = self._collect_readings(now, soc, individual, temp, grid)
        await self._notify(
            previous_action, decision, safety, price_info, soc, full_charge=full_charge
        )
        self._update_issues(safety, price_info, plan, now)
        self._record_history(now, tz, readings, price_info, decision)
        self._learn_consumption(now, tz, readings)
        self._review_quarter(now, tz, plan, decision=decision, readings=readings, soc=soc)

        return Snapshot(
            now=now,
            plan=plan,
            decision=decision,
            safety=safety,
            readings=readings,
            prices=price_info,
            executed=dict(self.executed),
            full_charge=full_charge,
            discharge_floor=floor,
        )

    def _rest_power_w(self, now: datetime, grid: Reading) -> float | None:
        """Grid power at which the battery neither charges nor discharges, measured now."""
        battery = self._role_reading("battery_power", now, POWER_FACTORS)
        max_age = self.settings.max_sensor_age_s
        if (
            grid.value is None
            or battery.value is None
            or any(r.age_s is None or r.age_s > max_age for r in (grid, battery))
        ):
            return None
        return grid.value - battery.value

    def _finish_full_charge(self, now: datetime) -> None:
        """The battery is full: switch off, so the next charge stops at the normal limit."""
        self._no_charge_since = None
        runtime = self.settings_manager.runtime
        runtime["last_full_charge"] = now.isoformat()
        if self._top_since is not None:
            minutes = (now - self._top_since).total_seconds() / 60
            runtime["full_charge_taper_min"] = remember_taper(self._taper_minutes, minutes)
        self._top_since, self._top_armed = None, False
        try:
            self.settings_manager.update({"charge_until_full": False})
        except SettingsValidationError as err:
            self.last_error = f"charge_until_full_not_reset: {', '.join(err.errors)}"

    def _deadband_w(self, decision: Decision) -> int:
        """Smallest setpoint change worth writing."""
        deadband = self.settings.setpoint_deadband_w
        if decision.hold and self.control_method == CONTROL_PERMANENT:
            # Following the house would write to flash all the time; the battery covers
            # the difference instead.
            return max(deadband, PERMANENT_HOLD_DEADBAND_W)
        return deadband

    async def _actuate(self, decision: Decision, safety: SafetyResult) -> None:
        settings = self.settings
        if settings.simulation:
            # Simulation was switched on while we held the setpoint: hand it back once
            # (retried on every update until the write succeeds). Otherwise never write.
            try:
                if "dess_active" in safety.codes():
                    self.actuator.forget()
                else:
                    await self.actuator.release(settings.normal_setpoint_w)
            except Exception as err:
                self.last_error = f"actuation_failed: {err}"
                _LOGGER.exception("Restoring the normal setpoint for simulation failed")
            self.actuator.state.desired_w = decision.setpoint_w
            return
        try:
            if decision.setpoint_w is None:
                if decision.controller == "dess":
                    # DESS is in control: never write, just forget our own state.
                    self.actuator.forget()
                else:
                    await self.actuator.release(settings.normal_setpoint_w)
                return
            await self.actuator.apply(
                decision.setpoint_w,
                simulation=False,
                active=decision.active,
                deadband_w=self._deadband_w(decision),
                refresh_s=settings.refresh_interval_s,
                force=not safety.control_allowed,
            )
        except Exception as err:
            self.last_error = f"actuation_failed: {err}"
            _LOGGER.exception("Actuation failed")

    def _collect_readings(
        self, now: datetime, soc: Reading, individual: list[Reading], temp: Reading, grid: Reading
    ) -> dict[str, Any]:
        def val(role: str, factors: dict[str, float] | None = None) -> float | None:
            return self._role_reading(role, now, factors).value

        capacity = self.limits.battery_capacity_kwh
        available = None
        if soc.value is not None and capacity > 0:
            available = round(capacity * soc.value / 100, 2)
        voltage = val("battery_voltage")
        ccl = self._current_limit("charge_current_limit", now)
        dcl = self._current_limit("discharge_current_limit", now)
        dess = self._state("dess_mode")
        ess = self._state("ess_mode")
        return {
            "soc": soc.value,
            "soc_age_s": soc.age_s,
            "soc_individual": [r.value for r in individual],
            "capacity_kwh": capacity,
            "available_kwh": available,
            "battery_power_w": val("battery_power", POWER_FACTORS),
            "grid_power_w": grid.value,
            "pv_power_w": val("pv_power", POWER_FACTORS),
            "ev_power_w": val("ev_charger_power", POWER_FACTORS),
            "battery_temp_c": temp.value,
            "battery_voltage_v": voltage,
            "ccl_a": ccl,
            "dcl_a": dcl,
            "bms_charge_limit_w": round(ccl * voltage) if ccl is not None and voltage else None,
            "bms_discharge_limit_w": round(dcl * voltage) if dcl is not None and voltage else None,
            "max_feed_in_w": val("max_feed_in", POWER_FACTORS),
            "max_discharge_w": val("max_discharge", POWER_FACTORS),
            "grid_import_kwh": val("grid_import_energy", ENERGY_FACTORS),
            "grid_export_kwh": val("grid_export_energy", ENERGY_FACTORS),
            "dess_state": dess.state if dess else None,
            "ess_mode": ess.state if ess else None,
        }

    def _prune_executed(self, now: datetime) -> None:
        cutoff = now - timedelta(days=2)
        for key in list(self.executed):
            try:
                if datetime.fromisoformat(key) < cutoff:
                    del self.executed[key]
            except ValueError:
                del self.executed[key]

    def _persist_runtime(self) -> None:
        runtime = self.settings_manager.runtime
        runtime["last_action"] = str(self.last_action)
        runtime["executed"] = self.executed
        self.settings_manager.async_schedule_save()

    def _learn_consumption(self, now: datetime, tz: Any, readings: dict[str, Any]) -> None:
        """Feed the household use of this update to the learned profile (issue #2).

        Solar and the EV charger count as 0 W when they are not configured, but an unknown
        reading of a configured one skips the update rather than guessing.
        """

        def optional(role: str, key: str) -> float | None:
            return readings[key] if self.entities.get(role) else 0.0

        pv = optional("pv_power", "pv_power_w")
        house = house_load_w(
            readings["grid_power_w"],
            readings["battery_power_w"],
            pv,
            optional("ev_charger_power", "ev_power_w"),
            self.settings.round_trip_efficiency,
        )
        self.consumption.add(now.astimezone(tz), house, pv)

    def _review_quarter(
        self,
        now: datetime,
        tz: Any,
        plan: Plan | None,
        *,
        decision: Decision,
        readings: dict[str, Any],
        soc: Reading,
    ) -> None:
        """Record what was planned for this quarter and what really happened (issue #23)."""
        slot = plan.slot_at(now) if plan is not None else None
        self.review.observe(
            now,
            None if slot is None else (slot.start, slot.end),
            ("idle", None, None, None)
            if slot is None
            else (str(slot.action), slot.power_w, slot.buy, slot.sell),
            {
                "action": str(decision.action),
                "reason": decision.reason,
                "blocked": tuple(decision.blocked),
                "battery_w": readings["battery_power_w"],
                "soc": soc.value,
                "simulation": self.settings.simulation,
            },
            tz,
        )

    def _usable_kwh(self, soc: Any) -> float | None:
        """Energy in the battery above the house floor, or None when unknown."""
        capacity = self.limits.battery_capacity_kwh
        if not isinstance(soc, (int, float)) or capacity <= 0:
            return None
        return max(float(soc) - house_floor(self.settings), 0.0) / 100 * capacity

    def _record_history(
        self,
        now: datetime,
        tz: Any,
        readings: dict[str, Any],
        prices: dict[str, Any],
        decision: Decision,
    ) -> None:
        self.history.add(
            Sample(
                day=now.astimezone(tz).date().isoformat(),
                timestamp=now.timestamp(),
                grid_import_total_kwh=readings["grid_import_kwh"],
                grid_export_total_kwh=readings["grid_export_kwh"],
                battery_power_w=readings["battery_power_w"],
                buy=prices.get("current_buy"),
                sell=prices.get("current_sell"),
                action=str(decision.action),
                active=not self.settings.simulation,
                grid_power_w=readings["grid_power_w"],
                efficiency=self.settings.round_trip_efficiency,
                wear=self.settings.battery_wear_cost,
                usable_kwh=self._usable_kwh(readings.get("soc")),
            )
        )
        self.history.schedule_save()

    async def _notify(
        self,
        previous: Action,
        decision: Decision,
        safety: SafetyResult,
        prices: dict[str, Any],
        soc: Reading,
        *,
        full_charge: FullChargeStatus,
    ) -> None:
        s = self.settings
        n = self.notifier
        reason = decision.reason
        reasons = (reason, *decision.blocked)
        if decision.action is Action.CHARGE and previous is not Action.CHARGE:
            await n.send(s, "charge_start", reason=reason)
        if previous is Action.CHARGE and decision.action is not Action.CHARGE:
            await n.send(s, "charge_stop", reason=reason)
        if decision.action is Action.SELL and previous is not Action.SELL:
            await n.send(s, "sell_start", reason=reason)
        if previous is Action.SELL and decision.action is not Action.SELL:
            await n.send(s, "sell_stop", reason=reason)
        buy = prices.get("current_buy")
        await n.edge(
            s,
            "negative_price",
            buy is not None and buy < 0,
            price=f"{buy:.3f}" if buy is not None else "",
        )
        await n.edge(s, "max_soc_reached", "max_soc_reached" in reasons, soc=soc.value)
        await n.edge(s, "battery_full", full_charge is FullChargeStatus.FULL, soc=soc.value)
        await n.edge(s, "min_sell_soc_reached", reason == "min_sell_soc_reached", soc=soc.value)
        codes = safety.codes()
        sensor_codes = [
            c
            for c in codes
            if c
            in (
                "soc_unknown",
                "soc_stale",
                "soc_invalid",
                "price_unavailable",
                "individual_soc_unavailable",
            )
        ]
        await n.edge(s, "sensor_unavailable", bool(sensor_codes), detail=", ".join(sensor_codes))
        comm = [
            c
            for c in codes
            if c
            in (
                "setpoint_entity_unavailable",
                "write_failures",
                "readback_mismatch",
                "setpoint_not_restored",
            )
        ]
        await n.edge(s, "communication_error", bool(comm), detail=", ".join(comm))
        await n.edge(
            s, "action_blocked", bool(decision.blocked), detail=", ".join(decision.blocked)
        )
        blocked = [i.code for i in safety.issues if i.severity is Severity.BLOCK_ALL]
        was_blocked = "safety_issue" in n._active
        await n.edge(s, "safety_issue", bool(blocked), detail=", ".join(blocked))
        if was_blocked and not blocked:
            await n.send(s, "recovered")

    def _sell_price_issues(
        self, prices: dict[str, Any], plan: Plan | None, now: datetime
    ) -> tuple[str | None, set[str]]:
        """(notice to show, notices to leave as they are) about the feed-in prices."""
        both = {"zonneplan_outdated", "sell_price_missing"}
        if plan is None or not any(not s.past and s.buy is not None for s in plan.slots):
            return None, both  # no prices at all right now: that says nothing about these
        if "sell_price_unavailable" not in plan.notes:
            self._no_sell_price_since = None
            return None, set()
        if "zonneplan_return_outdated" in prices.get("warnings", []):
            self._no_sell_price_since = None
            return "zonneplan_outdated", set()
        settings = self.settings
        sells = (
            settings.market_trading
            and settings.auto_sell
            and settings.strategy in SELLING_STRATEGIES
        )
        if not sells:
            self._no_sell_price_since = None
            return None, set()
        self._no_sell_price_since = self._no_sell_price_since or now
        if now - self._no_sell_price_since < SELL_PRICE_MISSING_AFTER:
            # Not long enough for a new notice. One from before a restart stays, so a
            # notice the user ignored does not come back.
            return None, {"sell_price_missing"}
        return "sell_price_missing", set()

    def _update_issues(
        self, safety: SafetyResult, prices: dict[str, Any], plan: Plan | None, now: datetime
    ) -> None:
        wanted: dict[str, dict[str, str]] = {}
        codes = safety.codes()
        if "dess_active" in codes:
            wanted["dess_active"] = {}
        if "setpoint_not_restored" in codes:
            wanted["setpoint_not_restored"] = {"entity": self.actuator.state.entity_id or "-"}
        if not self.settings.simulation:
            for code in ("write_failures", "readback_mismatch", "setpoint_entity_unavailable"):
                if code in codes:
                    wanted[code] = {"entity": self.actuator.state.entity_id or "-"}
        if "price_entity_missing" in prices.get("errors", []):
            wanted["price_entity_missing"] = {"entity": self.price_entity}
        configured: list[str] = []
        for role in ROLES:
            value = self.entities.get(role.key)
            configured.extend(str(v) for v in (value if isinstance(value, list) else [value]) if v)
        missing = [e for e in configured if self.hass.states.get(e) is None]
        if missing:
            wanted["entities_missing"] = {"entities": ", ".join(missing)}
        notice, unchanged = self._sell_price_issues(prices, plan, now)
        if notice:
            wanted[notice] = {}
        for code, placeholders in wanted.items():
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                f"{self.entry.entry_id}_{code}",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING
                if code in WARNING_ISSUES
                else ir.IssueSeverity.ERROR,
                learn_more_url=PRICING_DOCS if code == notice else None,
                translation_key=code,
                translation_placeholders={"title": self.entry.title, **placeholders},
            )
        kept = self._issues & unchanged
        for code in self._issues - set(wanted) - kept:
            ir.async_delete_issue(self.hass, DOMAIN, f"{self.entry.entry_id}_{code}")
        self._issues = set(wanted) | kept

    # -------------------------------------------------------------- actions
    async def async_set_mode(
        self, mode: ControlMode | str, duration_min: int | None = None
    ) -> None:
        mode = ControlMode(mode)
        changes: dict[str, Any] = {"control_mode": str(mode), "force_until": None}
        if mode in (ControlMode.FORCE_CHARGE, ControlMode.FORCE_SELL):
            minutes = duration_min or self.settings.force_max_minutes
            minutes = min(minutes, self.settings.force_max_minutes)
            changes["force_until"] = (dt_util.utcnow() + timedelta(minutes=minutes)).isoformat()
        self.settings_manager.update(changes)

    def snapshot_dict(self) -> dict[str, Any]:
        """Serialisable snapshot for the dashboard card and diagnostics."""
        data = self.data
        settings = self.settings
        base: dict[str, Any] = {
            "entry_id": self.entry.entry_id,
            "title": self.entry.title,
            "version": VERSION,
            "provider": self.provider,
            "control_method": self.control_method,
            "settings": settings.to_dict(),
            "limits": {
                "battery_capacity_kwh": self.limits.battery_capacity_kwh,
                "max_charge_power_w": self.limits.max_charge_power_w,
                "max_discharge_power_w": self.limits.max_discharge_power_w,
                "max_grid_import_w": self.limits.max_grid_import_w,
                "max_grid_export_w": self.limits.max_grid_export_w,
                "confirmed": self.limits.confirmed,
            },
            "overrides": dict(self.settings_manager.overrides),
            "actuator": self.actuator.state.as_dict(),
            "last_error": self.last_error,
            "time_zone": str(dt_util.get_default_time_zone()),
            "entities": self.entity_diagnostics(),
            "sensors": self._own_sensors(),
            "history": self.history.summary(
                _day_seconds(self.history.savings, dt_util.get_default_time_zone())
            ),
            "consumption": self.consumption.summary(
                dt_util.utcnow(), dt_util.get_default_time_zone()
            ),
        }
        if data is None:
            return base
        plan = data.plan
        next_charge = plan.next_action(data.now, Action.CHARGE) if plan else None
        next_sell = plan.next_action(data.now, Action.SELL) if plan else None
        base.update(
            {
                "now": data.now.isoformat(),
                "decision": data.decision.as_dict(),
                "safety": {
                    "status": data.safety.status,
                    "issues": [i.as_dict() for i in data.safety.issues],
                },
                "readings": data.readings,
                "prices": data.prices,
                "plan": plan.as_dict() if plan else None,
                "next_charge": next_charge.as_dict() if next_charge else None,
                "next_sell": next_sell.as_dict() if next_sell else None,
                "executed": data.executed,
                "discharge_floor": data.discharge_floor.as_dict(),
                "full_charge": {
                    "available": self.charge_limit_configured,
                    "status": str(data.full_charge),
                    "last_full": self.settings_manager.runtime.get("last_full_charge"),
                    "taper_min": self._taper_minutes,
                    "taper_quarters": taper_quarters(self._taper_minutes),
                },
            }
        )
        return base

    def _own_sensors(self) -> dict[str, str]:
        """Entity IDs of this integration's enabled sensors by key (users can rename them)."""
        prefix = f"{self.entry.entry_id}_"
        return {
            e.unique_id.removeprefix(prefix): e.entity_id
            for e in er.async_entries_for_config_entry(er.async_get(self.hass), self.entry.entry_id)
            if e.domain == "sensor" and not e.disabled
        }

    def entity_diagnostics(self) -> list[dict[str, Any]]:
        now = dt_util.utcnow()
        rows: list[dict[str, Any]] = []
        mapping: list[tuple[str, str]] = [("price_entity", self.price_entity)]
        if self.sell_price_entity:
            mapping.append(("sell_price_entity", self.sell_price_entity))
        for role in ROLES:
            value = self.entities.get(role.key)
            for entity_id in value if isinstance(value, list) else [value]:
                if entity_id:
                    mapping.append((role.key, str(entity_id)))
        for role_key, entity_id in mapping:
            state = self.hass.states.get(entity_id)
            rows.append(
                {
                    "role": role_key,
                    "entity_id": entity_id,
                    "state": None if state is None else state.state,
                    "unit": None if state is None else state.attributes.get("unit_of_measurement"),
                    "age_s": None if state is None else round(self._age(state, now)),
                    "available": state is not None and state.state.lower() not in UNAVAILABLE,
                }
            )
        return rows


def _day_seconds(days: dict[str, Any], tz: Any) -> dict[str, float]:
    """Length of each local day in seconds (23 or 25 hours on DST change days)."""
    out: dict[str, float] = {}
    for key in days:
        start = datetime.combine(date.fromisoformat(key), time(0), tz)
        end = datetime.combine(date.fromisoformat(key) + timedelta(days=1), time(0), tz)
        out[key] = (end.astimezone(UTC) - start.astimezone(UTC)).total_seconds()
    return out


def _quarter_starts(now: datetime) -> list[datetime]:
    """UTC starts of the quarters from the current one up to 48 hours ahead."""
    start = now.replace(minute=now.minute - now.minute % 15, second=0, microsecond=0)
    return [start + timedelta(minutes=15 * i) for i in range(48 * 4 + 1)]
