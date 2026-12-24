"""Real-time control decision for the current moment.

Combines the plan, the control mode, SoC hysteresis and the safety result into one
:class:`Decision`. Pure function; the coordinator persists ``last_action``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from ..safety.checks import SafetyResult
from .full_charge import FullChargeStatus
from .models import Action, Plan
from .power import (
    HOLD_ABOVE_TARGET,
    charge_setpoint,
    clamp_setpoint,
    hold_setpoint,
    sell_setpoint,
)
from .settings import ControlMode, InstallationLimits, Settings


@dataclass(slots=True)
class DecisionInput:
    plan: Plan | None
    settings: Settings
    limits: InstallationLimits
    safety: SafetyResult
    now: datetime
    soc: float | None
    soc_individual: list[float] = field(default_factory=list)
    current_buy: float | None = None
    last_action: Action = Action.IDLE
    force_until: datetime | None = None
    full_charge: FullChargeStatus = FullChargeStatus.OFF
    # Grid power at which the battery rests (house + EV charger - solar), measured now;
    # None = unknown or stale, then a full battery is not held.
    rest_power_w: float | None = None


# Charging stopped because there is enough energy in the battery, not because of a problem.
ENOUGH_ENERGY = ("max_soc_reached", "above_restart_soc", "charge_target_reached", "battery_full")


@dataclass(slots=True)
class Decision:
    action: Action
    setpoint_w: int | None  # None = do not write anything
    reason: str
    controller: str  # who is responsible for the active control
    blocked: list[str] = field(default_factory=list)
    planned_action: Action = Action.IDLE
    end_force: bool = False  # forced action finished -> coordinator returns to auto
    hold: bool = False  # idle, but the setpoint follows the house so the battery rests

    @property
    def active(self) -> bool:
        """The setpoint must be kept alive: it differs from the normal one."""
        return self.hold or self.action in (Action.CHARGE, Action.SELL)

    def as_dict(self) -> dict[str, object]:
        return {
            "action": str(self.action),
            "setpoint_w": self.setpoint_w,
            "reason": self.reason,
            "controller": self.controller,
            "blocked": list(self.blocked),
            "planned_action": str(self.planned_action),
            "hold": self.hold,
        }


def charge_soc(inp: DecisionInput) -> float | None:
    """SoC relevant for charging: the highest individual SoC if known."""
    values = [v for v in [inp.soc, *inp.soc_individual] if v is not None]
    return max(values) if values else None


def discharge_soc(inp: DecisionInput) -> float | None:
    """SoC relevant for discharging: the lowest individual SoC if known."""
    values = [v for v in [inp.soc, *inp.soc_individual] if v is not None]
    return min(values) if values else None


def may_charge(inp: DecisionInput, stop_soc: float, restart_soc: float) -> tuple[bool, str]:
    soc = charge_soc(inp)
    if soc is None:
        return False, "soc_unknown"
    if inp.full_charge.replaces_soc_limit:
        # Charge until full: the BMS decides when to stop, not the reported SoC.
        if inp.full_charge is FullChargeStatus.FULL:
            return False, "battery_full"
        if inp.full_charge is FullChargeStatus.BMS_BLOCKED:
            return False, "bms_charge_blocked"
        return True, ""
    if soc >= stop_soc:
        return False, "max_soc_reached"
    if inp.last_action is Action.CHARGE or soc < restart_soc:
        return True, ""
    return False, "above_restart_soc"


def may_sell(inp: DecisionInput, stop_soc: float, restart_soc: float) -> tuple[bool, str]:
    soc = discharge_soc(inp)
    if soc is None:
        return False, "soc_unknown"
    if soc <= stop_soc:
        return False, "min_sell_soc_reached"
    if inp.last_action is Action.SELL or soc >= restart_soc:
        return True, ""
    return False, "below_restart_sell_soc"


def _idle(inp: DecisionInput, reason: str, controller: str, **kw: object) -> Decision:
    return Decision(
        action=Action.IDLE,
        setpoint_w=clamp_setpoint(inp.settings.normal_setpoint_w, inp.limits),
        reason=reason,
        controller=controller,
        **kw,  # type: ignore[arg-type]
    )


def _hold_or_idle(inp: DecisionInput, why: str, limit_soc: float | None) -> Decision:
    """A planned charge quarter with enough energy in the battery.

    The price is low enough to charge, so the house should use the grid as well: at the
    normal setpoint it would empty the battery in the cheapest hours. Solar surplus still
    charges the battery, because the setpoint is never below the normal one.
    """
    idle = _idle(inp, why, "victron_ess", blocked=[why], planned_action=Action.CHARGE)
    soc = charge_soc(inp)
    if inp.rest_power_w is None or why not in ENOUGH_ENERGY or soc is None:
        return idle
    if limit_soc is not None and soc > limit_soc + HOLD_ABOVE_TARGET:
        return idle
    target = hold_setpoint(inp.rest_power_w, inp.settings, inp.limits)
    if idle.setpoint_w is None or target <= idle.setpoint_w:
        return idle
    return Decision(
        action=Action.IDLE,
        setpoint_w=target,
        reason="holding_battery",
        controller="victron_smart_ess",
        blocked=[why],
        planned_action=Action.CHARGE,
        hold=True,
    )


def decide(inp: DecisionInput) -> Decision:
    settings, limits, safety = inp.settings, inp.limits, inp.safety
    mode = settings.control_mode
    slot = inp.plan.slot_at(inp.now) if inp.plan else None
    planned = slot.action if slot else Action.IDLE

    if mode is ControlMode.OFF:
        return Decision(Action.NONE, None, "mode_off", "victron_ess", planned_action=planned)

    if not safety.control_allowed:
        blocked = [i.code for i in safety.issues if i.severity == "block_all"]
        if "dess_active" in blocked:
            return Decision(
                Action.NONE, None, "dess_active", "dess", blocked=blocked, planned_action=planned
            )
        return _idle(inp, "safety_block", "victron_ess", blocked=blocked, planned_action=planned)

    if mode is ControlMode.NORMAL_ESS:
        return _idle(inp, "mode_normal_ess", "victron_ess", planned_action=planned)

    if mode in (ControlMode.FORCE_CHARGE, ControlMode.FORCE_SELL):
        if inp.force_until is not None and inp.now >= inp.force_until:
            return _idle(
                inp, "force_expired", "victron_ess", planned_action=planned, end_force=True
            )
        if mode is ControlMode.FORCE_CHARGE:
            ok, why = may_charge(inp, settings.max_charge_soc, 101)
            if not ok:
                # The BMS may allow charging again (e.g. warmer cells): keep waiting until
                # the forced action expires.
                end = why != "bms_charge_blocked"
                return _idle(inp, why, "victron_ess", planned_action=planned, end_force=end)
            target = charge_setpoint(inp.current_buy, settings, limits)
            return Decision(Action.CHARGE, target, "force_charge", "manual", planned_action=planned)
        ok, why = may_sell(inp, settings.min_sell_soc, -1)
        if not ok:
            return _idle(inp, why, "victron_ess", planned_action=planned, end_force=True)
        return Decision(
            Action.SELL,
            sell_setpoint(settings, limits),
            "force_sell",
            "manual",
            planned_action=planned,
        )

    # ------------------------------------------------------------- automatic
    if not settings.market_trading:
        return _idle(inp, "market_trading_off", "victron_ess", planned_action=planned)
    if not safety.trading_allowed:
        blocked = [i.code for i in safety.issues if i.severity == "block_trading"]
        return _idle(inp, "trading_blocked", "victron_ess", blocked=blocked, planned_action=planned)
    if slot is None:
        return _idle(inp, "no_plan_for_now", "victron_ess", planned_action=planned)

    if planned is Action.CHARGE:
        if not settings.auto_charge and slot.override != "charge":
            return _idle(inp, "auto_charge_disabled", "victron_ess", planned_action=planned)
        stop, restart = settings.max_charge_soc, settings.restart_charge_soc
        lowered = slot.charge_limit_soc is not None and slot.override != "charge"
        if lowered and slot.charge_limit_soc is not None:
            # Solar-aware daily target: same hysteresis gap below the lower stop SoC, but
            # at most half the target so a low target can always be reached again.
            stop = min(slot.charge_limit_soc, stop)
            gap = max(settings.max_charge_soc - settings.restart_charge_soc, 0)
            restart = stop - min(gap, stop / 2)
        ok, why = may_charge(inp, stop, restart)
        if not ok and lowered and why == "max_soc_reached":
            why = "charge_target_reached"
        if not ok:
            return _hold_or_idle(inp, why, stop if lowered else None)
        target = charge_setpoint(slot.buy, settings, limits)
        reason = slot.reasons[-1] if slot.reasons else "planned_charge"
        return Decision(Action.CHARGE, target, reason, "victron_smart_ess", planned_action=planned)

    if planned is Action.SELL:
        if not settings.auto_sell and slot.override != "sell":
            return _idle(inp, "auto_sell_disabled", "victron_ess", planned_action=planned)
        ok, why = may_sell(inp, settings.min_sell_soc, settings.restart_sell_soc)
        if not ok:
            return _idle(inp, why, "victron_ess", blocked=[why], planned_action=planned)
        reason = slot.reasons[-1] if slot.reasons else "planned_sell"
        return Decision(
            Action.SELL,
            sell_setpoint(settings, limits),
            reason,
            "victron_smart_ess",
            planned_action=planned,
        )

    return _idle(inp, "no_action_planned", "victron_ess", planned_action=planned)
