"""Central quarter-hour planner.

The planner is the single source of truth for charge/sell planning. The coordinator uses
its output for control decisions and the dashboard renders exactly the same plan.

Algorithm (per calendar day, or one rolling 24 h window):

1. Split all price intervals into quarter hours (hourly prices become 4 equal quarters).
2. Exclude manually blocked quarters and recurring blocked windows.
3. Rank the N cheapest quarters (buy price, ties -> earliest) as charge candidates and the
   M most expensive remaining quarters (sell price, ties -> earliest) as sell candidates.
   A quarter can never be both.
4. Financially validate candidates:
   * sell:   sell - cost_basis / efficiency - wear >= min_margin, where cost_basis is the
             buy price of the cheapest charge candidates needed to replace the sold
             energy, the highest sell price first (replacement cost). In the
             balanced strategy a sell must also beat the expected future buy price
             (keeping the energy for own use would otherwise be worth more).
   * charge: justified by (a) the absolute cheap price, (b) energy-matched future sells
             (each sell quarter can only absorb ``sell_power * 0.25 h`` of energy, so one
             price spike cannot justify hours of charging) or (c) the self-use value
             (expected future buy price) depending on the strategy.
5. Solar-aware charge target (optional, see ``engine/solar.py``): on a dark day the
   cheapest quarters needed to reach the day's target are added when charging is not
   more expensive than buying later (self-use value); on a sunny day self-use charging
   stops at a lower SoC so the solar surplus has room.
   With a rolling horizon and learned household use the target is planned over the next
   24 h instead of per day, so it can wait for cheaper quarters after midnight
   (``_fill_ahead``).
   Charge power per quarter is the charge setpoint minus the household use, capped by the
   charge power the BMS allows right now (``PlanInput.bms_charge_w``, see ``bms_cap``).
6. Charge until full (optional, see ``engine/full_charge.py``): the first day that can
   still charge aims at 100 % plus the quarters for the last phase (learned from earlier
   full charges), under the same price rule as step 5. With a rolling horizon it is
   planned over the next 24 h in the same way as the target of step 5.
7. Apply manual quarter overrides.
8. Reserve for the house (balanced strategy, learned household use, see
   ``engine/consumption.py``): an automatic sell is dropped when the SoC forecast shows that
   its energy is needed for the house before the next charge, and buying it back then
   costs more than the sell brings (``reserve_for_house``).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from statistics import fmean

from .consumption import Expected
from .eta import soc_eta
from .full_charge import TAPER_QUARTERS
from .models import Action, DaySummary, Plan, PlanSlot, PriceSlot
from .power import (
    HOLD_ABOVE_TARGET,
    battery_charge_w,
    charge_setpoint,
    clamp_setpoint,
    hold_setpoint,
    sell_setpoint,
)
from .settings import Horizon, InstallationLimits, Settings, Strategy
from .solar import ChargeTarget, charge_target

QUARTER = timedelta(minutes=15)
QUARTER_H = 0.25

SELLING_STRATEGIES = {Strategy.BALANCED, Strategy.MAX_TRADING}
RANKED_CHARGE_STRATEGIES = {
    Strategy.BALANCED,
    Strategy.MAX_TRADING,
    Strategy.MAX_SELF_CONSUMPTION,
}


@dataclass(slots=True)
class PlanInput:
    prices: list[PriceSlot]
    settings: Settings
    limits: InstallationLimits
    now: datetime
    tz: tzinfo
    overrides: dict[str, str] = field(default_factory=dict)  # UTC ISO start -> action
    soc: float | None = None
    # Expected solar yield per local date (kWh); None = configured but unknown or stale.
    solar_kwh: dict[date, float | None] = field(default_factory=dict)
    # Charge until the BMS reports a full battery (once), instead of to max_charge_soc.
    charge_until_full: bool = False
    # Quarters planned for the last phase of charging until full (learned, see full_charge).
    taper_quarters: int = TAPER_QUARTERS
    # Charge power the BMS allows now (CCL x battery voltage, W); None = unknown or stale.
    bms_charge_w: float | None = None
    # Learned household load per future quarter start (UTC); empty while still learning.
    expected_load: dict[datetime, Expected] = field(default_factory=dict)
    # Start of the quarter in which charging towards the target has already started: that
    # quarter is finished, so a small SoC change cannot stop and restart it (issue #45).
    charging_slot: datetime | None = None


# Above this SoC the BMS lowers its charge current on purpose (absorption): that says
# nothing about the next charge, so the current limit is not used for planning then.
BMS_TAPER_SOC = 90.0


def bms_cap(inp: PlanInput) -> int | None:
    """Charge power limit from the BMS for planning, or None to plan without one.

    Only a known, positive limit at a known SoC below ``BMS_TAPER_SOC`` counts. 0 A at a
    lower SoC means the BMS blocks charging for now; the decision handles that, and the
    plan keeps its quarters for when charging is allowed again.
    """
    if inp.bms_charge_w is None or inp.bms_charge_w <= 0:
        return None
    if inp.soc is None or inp.soc >= BMS_TAPER_SOC:
        return None
    return int(inp.bms_charge_w)


# Charges with these reasons are not limited by the solar charge target: they pay off on
# their own (trade, very cheap price) or were chosen by the user.
UNLIMITED_CHARGE_REASONS = {"manual_override", "absolute_cheap_price", "trade_margin_ok"}


def slot_key(start: datetime) -> str:
    """Stable key for a quarter (UTC ISO string)."""
    return start.astimezone(UTC).isoformat()


def split_quarters(prices: list[PriceSlot]) -> list[PriceSlot]:
    """Split intervals into quarter hours. Later duplicates replace earlier ones."""
    by_start: dict[datetime, PriceSlot] = {}
    for price in prices:
        start = price.start.astimezone(UTC)
        end = price.end.astimezone(UTC)
        if end <= start or (end - start) > timedelta(hours=2):
            continue
        cursor = start
        while cursor < end:
            stop = min(cursor + QUARTER, end)
            by_start[cursor] = replace(price, start=cursor, end=stop)
            cursor = stop
    return [by_start[k] for k in sorted(by_start)]


def _in_blocked_window(slot: PriceSlot, settings: Settings, tz: tzinfo, action: Action) -> bool:
    if not settings.blocked_windows:
        return False
    local = slot.start.astimezone(tz)
    minute = local.hour * 60 + local.minute
    for window in settings.blocked_windows:
        what = window.get("action", "all")
        if what not in ("all", str(action)):
            continue
        try:
            start = int(window["start"][:2]) * 60 + int(window["start"][3:])
            end = int(window["end"][:2]) * 60 + int(window["end"][3:])
        except KeyError, ValueError, TypeError:
            continue
        if start <= end:
            if start <= minute < end:
                return True
        elif minute >= start or minute < end:  # window crosses midnight
            return True
    return False


def build_plan(inp: PlanInput) -> Plan:
    settings, limits, tz, now = inp.settings, inp.limits, inp.tz, inp.now
    eff = max(settings.round_trip_efficiency, 0.01)
    wear = settings.battery_wear_cost
    bms_w = bms_cap(inp)

    def charge_kwh(price: float | None) -> float:
        """Energy one charge quarter stores, after the house, the BMS and losses."""
        return battery_charge_w(price, settings, limits, bms_w) * QUARTER_H / 1000 * eff

    quarters = split_quarters(inp.prices)
    today = now.astimezone(tz).date()
    tomorrow = today + timedelta(days=1)
    quarters = [q for q in quarters if q.start.astimezone(tz).date() in (today, tomorrow)]

    slots: list[PlanSlot] = [
        PlanSlot(start=q.start, end=q.end, buy=q.buy, sell=q.sell, past=q.end <= now)
        for q in quarters
    ]
    by_key = {slot_key(s.start): s for s in slots}
    notes: list[str] = []
    if bms_w is not None and bms_w < battery_charge_w(None, settings, limits):
        notes.append("bms_charge_limit")

    if any(not s.past and s.buy is not None and s.sell is None for s in slots):
        notes.append("sell_price_unavailable")

    def blocked(slot: PlanSlot, action: Action) -> bool:
        override = inp.overrides.get(slot_key(slot.start))
        if override in ("idle", "block"):
            return True
        price = PriceSlot(slot.start, slot.end, slot.buy, slot.sell)
        return _in_blocked_window(price, settings, tz, action)

    # ---------------------------------------------------------------- grouping
    groups: list[list[PlanSlot]]
    if settings.horizon is Horizon.ROLLING:
        window_end = now + timedelta(hours=24)
        groups = [[s for s in slots if not s.past and s.start < window_end]]
    else:
        per_day: dict[date, list[PlanSlot]] = defaultdict(list)
        for slot in slots:
            per_day[slot.start.astimezone(tz).date()].append(slot)
        groups = [per_day[d] for d in sorted(per_day)]

    strategy = settings.strategy
    charge_candidates: list[PlanSlot] = []
    sell_kwh = abs(sell_setpoint(settings, limits)) * QUARTER_H / 1000
    cost_basis_by_slot: dict[int, float] = {}

    for group in groups:
        charge_pool = [s for s in group if s.buy is not None and not blocked(s, Action.CHARGE)]
        ranked_charge: list[PlanSlot] = []
        if strategy in RANKED_CHARGE_STRATEGIES and settings.charge_quarters > 0:
            ranked_charge = sorted(charge_pool, key=lambda s: (s.buy, s.start))[
                : settings.charge_quarters
            ]
        for slot in ranked_charge:
            slot.candidate = Action.CHARGE
            slot.reasons.append("cheapest_quarter")
        charge_candidates.extend(ranked_charge)
        chosen = {id(s) for s in ranked_charge}
        sell_pool = [
            s
            for s in group
            if id(s) not in chosen and s.sell is not None and not blocked(s, Action.SELL)
        ]
        ranked_sell: list[PlanSlot] = []
        if settings.sell_quarters > 0 and strategy is not Strategy.MANUAL:
            ranked_sell = sorted(sell_pool, key=lambda s: (-(s.sell or 0.0), s.start))[
                : settings.sell_quarters
            ]
        if ranked_charge:
            supply = [(s.buy, charge_kwh(s.buy)) for s in ranked_charge if s.buy is not None]
            bases = _replacement_costs(supply, sell_kwh, len(ranked_sell))
        else:
            buys = [s.buy for s in group if s.buy is not None]
            bases = [min(buys) if buys else 0.0] * len(ranked_sell)
        for slot, basis in zip(ranked_sell, bases, strict=True):
            slot.candidate = Action.SELL
            slot.reasons.append("most_expensive_quarter")
            cost_basis_by_slot[id(slot)] = basis

    charge_ids = {id(s) for s in charge_candidates}

    def self_use_value(after: datetime) -> float | None:
        """Expected value of stored energy for own use: mean future buy price."""
        future = [
            s.buy
            for s in slots
            if s.start >= after and s.buy is not None and id(s) not in charge_ids
        ]
        return fmean(future) if future else None

    def fill_value(after: datetime, price: float) -> float | None:
        """The same for the charge target, leaving out only quarters that are no dearer.

        A rejected candidate is a quarter in which the house still buys. Leaving it out, as
        above, would make later energy look more expensive than it is.
        """
        future = [s.buy for s in slots if s.start >= after and s.buy is not None and s.buy > price]
        return fmean(future) if future else None

    # ------------------------------------------------------------ sell checks
    approved_sells: list[PlanSlot] = []
    for slot in slots:
        if slot.candidate is not Action.SELL or slot.sell is None:
            continue
        basis = cost_basis_by_slot.get(id(slot), 0.0)
        slot.margin = slot.sell - basis / eff - wear
        if strategy not in SELLING_STRATEGIES:
            slot.rejected.append("strategy_no_sell")
            continue
        if slot.margin < settings.min_margin:
            slot.rejected.append("margin_too_low")
            continue
        if strategy is Strategy.BALANCED:
            suv = self_use_value(slot.end)
            if suv is not None and slot.sell - wear < suv:
                slot.rejected.append("better_for_self_use")
                continue
        if not settings.auto_sell:
            slot.rejected.append("auto_sell_disabled")
            continue
        slot.action = Action.SELL
        slot.reasons.append("trade_margin_ok")
        approved_sells.append(slot)

    # ---------------------------------------------- energy matched allocation
    charge_energy = {id(s): charge_kwh(s.buy) for s in charge_candidates}
    allocated: dict[int, float] = defaultdict(float)
    best_pair_margin: dict[int, float] = {}
    trade_cap = float("inf")
    if limits.battery_capacity_kwh > 0:
        trade_cap = (
            limits.battery_capacity_kwh
            * max(
                (100.0 if inp.charge_until_full else settings.max_charge_soc)
                - settings.min_sell_soc,
                0,
            )
            / 100
            * max(len(groups), 1)
        )
    total_allocated = 0.0
    for sell in sorted(approved_sells, key=lambda s: (-(s.sell or 0.0), s.start)):
        need = sell_kwh
        for charge in sorted(charge_candidates, key=lambda s: (s.buy, s.start)):
            if need <= 0 or total_allocated >= trade_cap:
                break
            if charge.end > sell.start or charge.buy is None or sell.sell is None:
                continue
            pair_margin = sell.sell - charge.buy / eff - wear
            if pair_margin < settings.min_margin:
                continue
            room = charge_energy[id(charge)] - allocated[id(charge)]
            if room <= 0:
                continue
            amount = min(need, room, trade_cap - total_allocated)
            allocated[id(charge)] += amount
            total_allocated += amount
            need -= amount
            best_pair_margin[id(charge)] = max(best_pair_margin.get(id(charge), -1e9), pair_margin)

    # ----------------------------------------------------------- charge checks
    for slot in charge_candidates:
        if slot.buy is None:
            continue
        trade_ok = strategy in SELLING_STRATEGIES and allocated[id(slot)] > 0
        suv = self_use_value(slot.end)
        self_margin = None if suv is None else suv - slot.buy / eff - wear
        self_ok = self_margin is not None and self_margin >= settings.min_margin
        margins = [m for m in (best_pair_margin.get(id(slot)), self_margin) if m is not None]
        slot.margin = max(margins) if margins else None
        if not trade_ok and not self_ok:
            slot.rejected.append("margin_too_low" if margins else "no_future_value")
            continue
        if not settings.auto_charge:
            slot.rejected.append("auto_charge_disabled")
            continue
        slot.action = Action.CHARGE
        if trade_ok:
            slot.reasons.append("trade_margin_ok")
        if self_ok:
            slot.reasons.append("self_use_value_ok")

    # ------------------------------------------------ solar charge target
    targets: dict[date, ChargeTarget] = {}
    can_fill = (
        strategy in RANKED_CHARGE_STRATEGIES
        and settings.auto_charge
        and limits.battery_capacity_kwh > 0
    )

    def fill(day: date, target_soc: float, extra_quarters: int = 0) -> bool:
        start_soc = inp.soc if day == today and inp.soc is not None else 0.0
        return _fill_to_target(
            [s for s in slots if s.start.astimezone(tz).date() == day],
            limits.battery_capacity_kwh * (target_soc - start_soc) / 100,
            now=now,
            charging_slot=inp.charging_slot,
            extra_quarters=extra_quarters,
            # A manual sell is applied later, so that quarter cannot supply any charge.
            is_blocked=lambda s: (
                blocked(s, Action.CHARGE) or inp.overrides.get(slot_key(s.start)) == "sell"
            ),
            energy_value=fill_value,
            charge_kwh=charge_kwh,
            settings=settings,
        )

    # Days on which charging continues until full. Tomorrow only when today is not enough:
    # the switch turns itself off once the battery is full.
    full_days: set[date] = set()
    load = inp.expected_load if settings.consumption_planning else {}
    ahead: _Ahead | None = None
    rolling_fill = can_fill and settings.horizon is Horizon.ROLLING
    if inp.charge_until_full and rolling_fill:
        ahead = _look_ahead_full(slots, inp, load)
    if ahead is not None:
        full_days = {today, tomorrow}
    elif inp.charge_until_full:
        for day in (today, tomorrow):
            full_days.add(day)
            if can_fill and fill(day, 100.0, inp.taper_quarters):
                break

    if settings.solar_charging:
        targets = {
            d: charge_target(inp.solar_kwh.get(d), settings, limits) for d in (today, tomorrow)
        }
        if any(t.reason == "solar_unknown" for t in targets.values()):
            notes.append("solar_forecast_unavailable")
        if rolling_fill and not full_days:
            ahead = _look_ahead(slots, targets, inp, load)
        if can_fill and ahead is None:
            for day, fill_target in targets.items():
                if day in full_days or fill_target.reason == "solar_unknown":
                    continue  # unknown forecast: keep the normal, price-only plan
                fill(day, fill_target.soc)

    # ------------------------------------------------- absolute cheap price
    if strategy is not Strategy.MANUAL:
        for slot in slots:
            if slot.buy is None or slot.buy > settings.absolute_charge_price:
                continue
            if slot.action is Action.SELL or blocked(slot, Action.CHARGE):
                continue
            if not settings.auto_charge:
                if "auto_charge_disabled" not in slot.rejected:
                    slot.rejected.append("auto_charge_disabled")
                continue
            slot.action = Action.CHARGE
            slot.rejected = [
                r for r in slot.rejected if r not in ("margin_too_low", "no_future_value")
            ]
            if "absolute_cheap_price" not in slot.reasons:
                slot.reasons.append("absolute_cheap_price")

    # ------------------------------------------------------ manual overrides
    for key, override in inp.overrides.items():
        target = by_key.get(key)
        if target is None:
            continue
        target.override = override
        if override == "charge":
            target.action = Action.CHARGE
            target.reasons.append("manual_override")
        elif override == "sell":
            target.action = Action.SELL
            target.reasons.append("manual_override")
        elif override in ("idle", "block"):
            target.action = Action.IDLE
            target.rejected.append("manual_block")

    def charges_on(day: date) -> bool:
        return any(
            s.action is Action.CHARGE and not s.past and s.start.astimezone(tz).date() == day
            for s in slots
        )

    own_targets = dict(targets)
    for day in full_days:
        # Looking ahead, the quarters are only added below.
        if ahead is not None or charges_on(day):
            targets[day] = ChargeTarget(100.0, "until_full", inp.solar_kwh.get(day))

    for slot in slots:
        day_target = targets.get(slot.start.astimezone(tz).date())
        if (
            slot.action is Action.CHARGE
            and day_target is not None
            and day_target.lowered
            and not UNLIMITED_CHARGE_REASONS.intersection(slot.reasons)
        ):
            slot.charge_limit_soc = day_target.soc
        if (
            _in_blocked_window(
                PriceSlot(slot.start, slot.end, slot.buy, slot.sell), settings, tz, Action.CHARGE
            )
            or _in_blocked_window(
                PriceSlot(slot.start, slot.end, slot.buy, slot.sell), settings, tz, Action.SELL
            )
        ) and "blocked_window" not in slot.rejected:
            slot.rejected.append("blocked_window")
        if slot.action is Action.CHARGE:
            slot.power_w = charge_setpoint(slot.buy, settings, limits)
        elif slot.action is Action.SELL:
            slot.power_w = sell_setpoint(settings, limits)
        else:
            slot.power_w = clamp_setpoint(settings.normal_setpoint_w, limits)

    if ahead is not None and inp.soc is not None:

        def day_limit(slot: PlanSlot) -> float:
            return targets[slot.start.astimezone(tz).date()].soc

        def add_charge(slot: PlanSlot, limit_soc: float) -> None:
            slot.charge_limit_soc = limit_soc if limit_soc < settings.max_charge_soc else None
            if slot.action is Action.CHARGE:
                return  # already planned, only its limit changes
            slot.action = Action.CHARGE
            slot.rejected = [
                r for r in slot.rejected if r not in ("margin_too_low", "no_future_value")
            ]
            slot.reasons.append("charge_target_fill")
            slot.power_w = charge_setpoint(slot.buy, settings, limits)

        _fill_ahead(
            [s for s in slots if not s.past and s.start < ahead.end],
            inp.soc,
            ahead.target_soc,
            pool=[
                s
                for s in slots
                if not s.past
                and s.start < ahead.end
                and s.start.astimezone(tz).date() not in ahead.closed_days
                and s.buy is not None
                and s.action is Action.IDLE
                and s.override is None
                and not blocked(s, Action.CHARGE)
                and charge_kwh(s.buy) > 0
            ],
            charging_slot=inp.charging_slot,
            add=add_charge,
            day_limit=day_limit,
            energy_value=fill_value,
            charge_kwh=charge_kwh,
            settings=settings,
            limits=limits,
            now=now,
            load=load,
            bms_w=bms_w,
            until_full=inp.charge_until_full,
            extra_quarters=inp.taper_quarters if inp.charge_until_full else 0,
        )
        for day in full_days:
            if charges_on(day):
                continue
            if day in own_targets:
                targets[day] = own_targets[day]
            else:
                targets.pop(day, None)

    if load and strategy is Strategy.BALANCED and inp.soc is not None:
        _reserve_for_house(
            slots,
            inp.soc,
            settings=settings,
            limits=limits,
            now=now,
            load=load,
            bms_w=bms_w,
            until_full=inp.charge_until_full,
        )

    if strategy is Strategy.MANUAL:
        notes.append("manual_strategy")

    days = [
        _summarise(
            day,
            [s for s in slots if s.start.astimezone(tz).date() == day],
            tz,
            settings,
            limits,
            target=targets.get(day),
        )
        for day in (today, tomorrow)
    ]
    tomorrow_available = days[1].complete
    if not tomorrow_available:
        notes.append("tomorrow_prices_unavailable")

    forecast = _soc_forecast(
        slots,
        inp.soc,
        settings,
        limits,
        now,
        until_full=inp.charge_until_full,
        bms_w=bms_w,
        load=load,
    )
    return Plan(
        created=now,
        slots=slots,
        days=days,
        tomorrow_available=tomorrow_available,
        soc_forecast=forecast,
        notes=notes,
        soc_eta=soc_eta(
            forecast,
            full_soc=_full_soc(slots, settings, now, until_full=inp.charge_until_full),
            # Without learned use the forecast only moves with planned actions: selling
            # stops at the sell minimum. With learned use the house drains further.
            empty_soc=house_floor(settings) if load else settings.min_sell_soc,
        ),
    )


def _full_soc(
    slots: list[PlanSlot], settings: Settings, now: datetime, *, until_full: bool
) -> float:
    """What "full" means for the current plan: the limit of the next charge quarter."""
    if until_full:
        return 100.0
    for slot in slots:
        if slot.end > now and slot.action is Action.CHARGE:
            return (
                slot.charge_limit_soc
                if slot.charge_limit_soc is not None
                else settings.max_charge_soc
            )
    return settings.max_charge_soc


def _fill_to_target(
    day_slots: list[PlanSlot],
    need_kwh: float,
    *,
    now: datetime,
    charging_slot: datetime | None = None,
    extra_quarters: int = 0,
    is_blocked: Callable[[PlanSlot], bool],
    energy_value: Callable[[datetime, float], float | None],
    charge_kwh: Callable[[float], float],
    settings: Settings,
) -> bool:
    """Add the cheapest quarters needed to bring the battery up to the day's target.

    ``extra_quarters`` are planned on top, for the last phase of charging until full.
    Returns whether the target (and the extra quarters) fit in the day.

    A quarter is only added when charging saves at least ``solar_fill_min_margin`` per kWh
    compared with buying the energy later (expected future buy price), after efficiency
    loss and wear. A quarter that only breaks even is not worth charging. The SoC at the start of a future day is unknown,
    so it is assumed empty: this may plan more quarters than needed, but charging always
    stops at the target (``engine/decision.py``).

    ``charging_slot`` is the quarter that is already charging towards the target. It goes
    first, whatever is still needed: otherwise every percent of SoC could drop it from the
    plan and add it again. It must still be worth its price.
    """
    eff = max(settings.round_trip_efficiency, 0.01)
    pool = [
        s
        for s in day_slots
        if not s.past and s.buy is not None and s.action is not Action.SELL and not is_blocked(s)
    ]
    for slot in sorted(pool, key=lambda s: (s.start != charging_slot, s.buy, s.start)):
        if need_kwh <= 0 and extra_quarters <= 0 and slot.start != charging_slot:
            return True
        assert slot.buy is not None
        # Only the rest of the running quarter can still charge.
        left = (slot.end - max(slot.start, now)) / (slot.end - slot.start)
        energy = charge_kwh(slot.buy) * left
        if energy <= 0:
            break
        if slot.action is Action.CHARGE:
            if need_kwh > 0:
                need_kwh -= energy
            else:
                extra_quarters -= 1
            continue
        value = energy_value(slot.end, slot.buy)
        if value is None:
            continue
        gain = value - slot.buy / eff - settings.battery_wear_cost
        if gain < settings.solar_fill_min_margin:
            continue
        slot.action = Action.CHARGE
        slot.rejected = [r for r in slot.rejected if r not in ("margin_too_low", "no_future_value")]
        slot.reasons.append("charge_target_fill")
        if need_kwh > 0:
            need_kwh -= energy
        else:
            extra_quarters -= 1
    return need_kwh <= 0 and extra_quarters <= 0


@dataclass(frozen=True, slots=True)
class _Ahead:
    """What the charge target is planned for with a rolling horizon."""

    end: datetime
    target_soc: float
    closed_days: frozenset[date]  # days whose own (lower) target is already reached


def _look_ahead_full(
    slots: list[PlanSlot], inp: PlanInput, load: dict[datetime, Expected]
) -> _Ahead | None:
    """As ``_look_ahead``, for charging until full: 100 % whatever the sun does."""
    today = inp.now.astimezone(inp.tz).date()
    full = ChargeTarget(100.0, "until_full")
    return _look_ahead(slots, {today: full, today + timedelta(days=1): full}, inp, load)


def _look_ahead(
    slots: list[PlanSlot],
    targets: dict[date, ChargeTarget],
    inp: PlanInput,
    load: dict[datetime, Expected],
) -> _Ahead | None:
    """The next 24 h as far as prices are known, or None to plan per calendar day.

    Waiting for a cheaper quarter is only safe when the household use until then is known,
    so every quarter needs an expected load. A day without a known solar forecast has no
    target; then nothing is planned across midnight.
    """
    today = inp.now.astimezone(inp.tz).date()
    tomorrow = today + timedelta(days=1)
    if inp.soc is None or targets[today].reason == "solar_unknown":
        return None
    known = {d: 0 for d in (today, tomorrow)}
    for slot in slots:
        if slot.buy is not None:
            known[slot.start.astimezone(inp.tz).date()] += 1
    end = datetime.combine(tomorrow, time.min, inp.tz).astimezone(UTC)
    target = targets[today]
    if (
        known[tomorrow] >= _expected_quarters(tomorrow, inp.tz)
        and targets[tomorrow].reason != "solar_unknown"
    ):
        end = inp.now + timedelta(hours=24)
        target = targets[tomorrow]
    window = [s for s in slots if not s.past and s.start < end]
    if not window or any(s.start not in load for s in window):
        return None
    # The day after a sunny day can have a higher target; do not plan it on the sunny day.
    closed = frozenset(
        {today} if targets[today].soc < target.soc and inp.soc >= targets[today].soc else ()
    )
    return _Ahead(end, target.soc, closed)


def _fill_ahead(
    window: list[PlanSlot],
    soc: float,
    target_soc: float,
    *,
    pool: list[PlanSlot],
    charging_slot: datetime | None,
    add: Callable[[PlanSlot, float], None],
    day_limit: Callable[[PlanSlot], float],
    energy_value: Callable[[datetime, float], float | None],
    charge_kwh: Callable[[float], float],
    settings: Settings,
    limits: InstallationLimits,
    now: datetime,
    load: dict[datetime, Expected],
    bms_w: int | None,
    until_full: bool = False,
    extra_quarters: int = 0,
) -> None:
    """Plan charging towards the target over the next 24 h (issue #47).

    1. The cheapest quarters are added until the SoC forecast, which includes the household
       use while waiting, reaches the target in a charge quarter. The price rule is the
       same as in ``_fill_to_target``, and so is finishing the running quarter. These
       quarters stop at the target, also on a day with a higher one: that room is for the
       sun of tomorrow.
    2. Where the battery would run empty before that, the cheapest earlier quarter is added
       when storing its energy is cheaper than what the house would pay by then. The house
       uses that energy, so only the limit of the day itself applies to it.

    Charging ``until_full`` also needs ``extra_quarters`` that start at the target, without
    a discharge in between, for the last phase in which the SoC already reads 100 %.
    """
    # The switch stays on until the last phase is done, so every charge may go to 100 %.
    level_settings = replace(settings, max_charge_soc=100.0) if until_full else settings
    eff = max(settings.round_trip_efficiency, 0.01)
    wear, margin = settings.battery_wear_cost, settings.solar_fill_min_margin
    left = sorted(pool, key=lambda s: (s.start != charging_slot, s.buy, s.start))

    def cost(slot: PlanSlot) -> float:
        return (slot.buy or 0.0) / eff + wear + margin

    def levels() -> list[float]:
        """SoC at the start of every quarter, and at the end of the last one."""
        points = _soc_forecast(window, soc, level_settings, limits, now, bms_w=bms_w, load=load)
        return [level for _, level in points or []]

    def reached(at: list[float]) -> bool:
        enough = target_soc - SHORT_TOLERANCE
        charging = [i for i, s in enumerate(window) if s.action is Action.CHARGE]
        if extra_quarters <= 0:
            return any(at[i + 1] >= enough for i in charging)
        last_phase = 0
        for i in charging:
            # Only a quarter that starts full counts; after a discharge it starts again.
            last_phase = last_phase + 1 if at[i] >= enough else 0
            if last_phase >= extra_quarters:
                return True
        return False

    at = levels()
    if not at:
        return
    for slot in list(left):
        if slot.start != charging_slot and reached(at):
            break
        value = energy_value(slot.end, slot.buy or 0.0)
        if value is None or value < cost(slot):
            continue
        limit = min(target_soc, day_limit(slot))
        add(slot, limit)
        if limit >= day_limit(slot):
            left.remove(slot)  # nothing more to gain from it below
        at = levels()

    # ------------------------------------------------ bridge to the cheap quarters
    index = 0
    while index < len(window):
        short = window[index]
        if short.action is Action.CHARGE or not _house_short(
            short, at[index], load[short.start], settings=settings, limits=limits, now=now
        ):
            index += 1
            continue
        # Energy stored before the battery was last full cannot last any longer.
        full = max((i for i in range(index) if at[i + 1] >= day_limit(window[i])), default=-1)
        earlier = [s for s in left if any(s is w for w in window[full + 1 : index])]
        best = min(earlier, key=lambda s: (s.buy or 0.0, s.start), default=None)
        if best is None or _bridge_value(window[index:], load, charge_kwh(best.buy or 0.0)) < cost(
            best
        ):
            index += 1
            continue
        add(best, day_limit(best))
        left.remove(best)
        at = levels()
        index = 0


def _bridge_value(
    slots: list[PlanSlot], load: dict[datetime, Expected], energy_kwh: float
) -> float:
    """Average price of what ``energy_kwh`` replaces from the first of ``slots`` on.

    First the house use up to the next charge quarter; whatever is left then saves charging
    at the price of that quarter.
    """
    rest, saved = energy_kwh, 0.0
    price = 0.0
    for slot in slots:
        price = slot.buy or 0.0
        if slot.action is Action.CHARGE:
            break
        used = min(max(load[slot.start].net_w, 0.0) * QUARTER_H / 1000, rest)
        saved += used * price
        rest -= used
        if rest <= 0:
            break
    else:
        price = 0.0  # no charge follows: energy that is left has no known use
    return (saved + rest * price) / energy_kwh


def _replacement_costs(
    supply: list[tuple[float, float]], need_kwh: float, count: int
) -> list[float]:
    """Buy price per kWh of the energy that replaces each of ``count`` sell quarters.

    ``supply`` holds (price, deliverable kWh), cheapest first. Every sell quarter uses the
    cheapest energy that is left; a shortage is valued at the most expensive candidate.
    """
    left = [list(item) for item in supply]
    costs: list[float] = []
    for _ in range(count):
        if need_kwh <= 0:
            costs.append(supply[0][0])
            continue
        need, cost = need_kwh, 0.0
        for item in left:
            amount = min(need, item[1])
            cost += amount * item[0]
            item[1] -= amount
            need -= amount
            if need <= 0:
                break
        costs.append((cost + need * supply[-1][0]) / need_kwh)
    return costs


def _explain_no_charge(
    slots: list[PlanSlot], settings: Settings, tz: tzinfo
) -> tuple[str | None, float | None, float | None]:
    """Main reason why a day has no charge quarter: (code, best value, limit)."""
    buys = [s.buy for s in slots if s.buy is not None]
    if not buys or any(s.action is Action.CHARGE for s in slots):
        return None, None, None
    if settings.strategy is Strategy.MANUAL:
        return None, None, None  # covered by the manual_strategy note
    if not settings.auto_charge:
        return "auto_charge_disabled", None, None
    cheapest, fixed = min(buys), settings.absolute_charge_price
    if cheapest <= fixed:
        return "charge_blocked", None, None
    if settings.strategy is Strategy.CHEAP_CHARGE_ONLY:
        return "above_fixed_price", cheapest, fixed
    if settings.charge_quarters == 0:
        return "charge_quarters_zero", None, None
    sells = settings.strategy in SELLING_STRATEGIES and settings.auto_sell
    charge = [s for s in slots if s.candidate is Action.CHARGE]
    if not charge:
        # Rolling horizon: the cheapest quarters can all fall on the other day.
        blocked = all(
            s.override in ("idle", "block")
            or _in_blocked_window(
                PriceSlot(s.start, s.end, s.buy, s.sell), settings, tz, Action.CHARGE
            )
            for s in slots
        )
        return ("charge_blocked" if blocked else "no_charge_candidates"), None, None
    margins = [s.margin for s in charge if s.margin is not None]
    if sells:
        margins += [s.margin for s in slots if s.candidate is Action.SELL and s.margin is not None]
    if margins and max(margins) < settings.min_margin:
        return "margin_below_minimum", round(max(margins), 5), settings.min_margin
    return "no_useful_charge", None, None


def _expected_quarters(day: date, tz: tzinfo) -> int:
    start = datetime.combine(day, time.min, tz)
    end = datetime.combine(day + timedelta(days=1), time.min, tz)
    return int((end.astimezone(UTC) - start.astimezone(UTC)) / QUARTER)


def _summarise(
    day: date,
    slots: list[PlanSlot],
    tz: tzinfo,
    settings: Settings,
    limits: InstallationLimits,
    *,
    target: ChargeTarget | None = None,
) -> DaySummary:
    buys = [s.buy for s in slots if s.buy is not None]
    sells = [s.sell for s in slots if s.sell is not None]
    sell_slots = [s for s in slots if s.action is Action.SELL and s.margin is not None]
    sell_kwh = abs(sell_setpoint(settings, limits)) * QUARTER_H / 1000
    margin = round(sum((s.margin or 0.0) * sell_kwh for s in sell_slots), 4) if sell_slots else None
    reason, value, limit = _explain_no_charge(slots, settings, tz)
    return DaySummary(
        date=day.isoformat(),
        complete=len(buys) >= _expected_quarters(day, tz),
        slots=len(slots),
        avg_buy=round(fmean(buys), 5) if buys else None,
        avg_sell=round(fmean(sells), 5) if sells else None,
        min_buy=min(buys) if buys else None,
        max_buy=max(buys) if buys else None,
        min_sell=min(sells) if sells else None,
        max_sell=max(sells) if sells else None,
        charge_quarters=sum(1 for s in slots if s.action is Action.CHARGE),
        sell_quarters=sum(1 for s in slots if s.action is Action.SELL),
        expected_margin_eur=margin,
        no_charge_reason=reason,
        no_charge_value=value,
        no_charge_limit=limit,
        charge_target_soc=None if target is None else target.soc,
        charge_target_reason=None if target is None else target.reason,
        expected_solar_kwh=(
            None if target is None or target.expected_kwh is None else round(target.expected_kwh, 2)
        ),
    )


def _soc_forecast(
    slots: list[PlanSlot],
    soc: float | None,
    settings: Settings,
    limits: InstallationLimits,
    now: datetime,
    *,
    until_full: bool = False,
    bms_w: int | None = None,
    load: dict[datetime, Expected] | None = None,
) -> list[tuple[datetime, float]] | None:
    """Rough SoC prediction, labelled as a forecast in the UI.

    Without learned household use it follows planned actions only: a charge quarter adds
    the charge setpoint minus ``charge_house_load_w``, a sell quarter the sell setpoint,
    and idle quarters stay flat. With ``load`` (expected net load = house - solar per
    quarter) every quarter moves the battery by ``grid setpoint - net load``: idle quarters
    drain towards ``battery_floor_soc`` in the evening and fill with solar surplus.
    With ``until_full`` the first charge goes to 100 %, after that the normal limits apply.
    """
    if soc is None or limits.battery_capacity_kwh <= 0:
        return None
    capacity = limits.battery_capacity_kwh
    eff_one_way = settings.round_trip_efficiency**0.5
    level = soc
    points: list[tuple[datetime, float]] = [(now, round(level, 1))]
    for slot in slots:
        if slot.end <= now:
            continue
        limit = (
            slot.charge_limit_soc if slot.charge_limit_soc is not None else settings.max_charge_soc
        )
        if until_full:
            limit = 100.0
        # The running quarter only has its remaining part left.
        hours = min((slot.end - max(slot.start, now)).total_seconds() / 3600, QUARTER_H)
        expected = (load or {}).get(slot.start)
        if expected is not None:
            level = _step_with_load(
                slot,
                level,
                limit=limit,
                expected=expected,
                settings=settings,
                capacity=capacity,
                bms_w=bms_w,
                normal_w=clamp_setpoint(settings.normal_setpoint_w, limits),
                hold_w=hold_setpoint(expected.net_w, settings, limits),
                hours=hours,
            )
            until_full = until_full and not (slot.action is Action.CHARGE and level >= 100)
            points.append((slot.end, round(level, 1)))
            continue
        if slot.action is Action.CHARGE and level < limit:
            charge_w = max(slot.power_w - settings.charge_house_load_w, 0)
            if bms_w is not None:
                charge_w = min(charge_w, bms_w)
            level += charge_w * hours / 1000 * eff_one_way / capacity * 100
            level = min(level, limit)
            until_full = until_full and level < 100
        elif slot.action is Action.SELL and level > settings.min_sell_soc:
            level -= abs(slot.power_w) * hours / 1000 / eff_one_way / capacity * 100
            level = max(level, settings.min_sell_soc)
        points.append((slot.end, round(level, 1)))
    return points


def house_floor(settings: Settings) -> float:
    """SoC down to which the battery supplies the house.

    Never above ``min_sell_soc``: a low sell minimum must not be blocked by this setting,
    so it is limited here instead of being a validation error that would stop every
    settings change on such an installation.
    """
    return min(settings.battery_floor_soc, settings.min_sell_soc)


def _step_with_load(
    slot: PlanSlot,
    level: float,
    *,
    limit: float,
    expected: Expected,
    settings: Settings,
    capacity: float,
    bms_w: int | None,
    normal_w: int,
    hold_w: int,
    hours: float = QUARTER_H,
) -> float:
    """SoC after one quarter: the battery takes ``grid setpoint - net load`` (AC side).

    A charge quarter below its limit and a sell quarter above the sell minimum use their
    planned setpoint. A charge quarter whose limit is reached holds the battery: the grid
    supplies the house. Every other quarter runs normal ESS with the normal grid setpoint:
    solar surplus fills up to 100 %, the house drains down to the floor.
    """
    one_way = settings.round_trip_efficiency**0.5

    def move(ac_w: float, low: float, high: float) -> float:
        if ac_w >= 0:
            if bms_w is not None:  # the BMS limits charging from the grid and from solar
                ac_w = min(ac_w, bms_w)
            if level >= high:
                return level
            return min(level + ac_w * hours / 1000 * one_way / capacity * 100, high)
        if level <= low:
            return level
        return max(level + ac_w * hours / 1000 / one_way / capacity * 100, low)

    if slot.action is Action.CHARGE and level < limit:
        return move(slot.power_w - expected.net_w, house_floor(settings), limit)
    if slot.action is Action.SELL and level > settings.min_sell_soc:
        return move(slot.power_w - expected.net_w, settings.min_sell_soc, 100.0)
    if slot.action is Action.CHARGE and (
        slot.charge_limit_soc is None or level <= limit + HOLD_ABOVE_TARGET
    ):
        # Zero while the grid limits allow it; solar surplus still charges.
        return move(hold_w - expected.net_w, house_floor(settings), 100.0)
    return move(normal_w - expected.net_w, house_floor(settings), 100.0)


# SoC percent: the forecast is rounded to one decimal.
SHORT_TOLERANCE = 0.1


def _house_short(
    slot: PlanSlot,
    level: float,
    expected: Expected,
    *,
    settings: Settings,
    limits: InstallationLimits,
    now: datetime,
) -> bool:
    """Whether the house has to import in this quarter because the battery runs out.

    ``level`` is the SoC at the start of the quarter. The battery must supply what the
    house needs above the normal grid setpoint (plus the export of a sell quarter); the
    house is short only when that is more than the battery holds above the floor.
    """
    capacity = limits.battery_capacity_kwh
    normal = clamp_setpoint(settings.normal_setpoint_w, limits)
    house_w = expected.net_w - normal
    if house_w <= 0 or capacity <= 0:
        return False
    out_w = house_w
    if slot.action is Action.SELL:
        out_w = expected.net_w - slot.power_w  # house plus export
    hours = min((slot.end - max(slot.start, now)).total_seconds() / 3600, QUARTER_H)
    one_way = settings.round_trip_efficiency**0.5
    needed = out_w * hours / 1000 / one_way / capacity * 100
    return needed > max(level - house_floor(settings), 0.0) + SHORT_TOLERANCE


def _reserve_for_house(
    slots: list[PlanSlot],
    soc: float,
    *,
    settings: Settings,
    limits: InstallationLimits,
    now: datetime,
    load: dict[datetime, Expected],
    bms_w: int | None,
    until_full: bool,
) -> None:
    """Drop automatic sells whose energy the house needs before the next refill.

    Uses the same SoC forecast as the chart. Where the battery would run down to the
    household floor (the house then buys from the grid), the automatic sells since the
    battery was last refilled (a charge quarter, or solar surplus up to 100 %) are
    candidates; the cheapest one is dropped when buying the energy back then costs more
    than it sold for. Repeats until no sell is worth dropping. Manual sells are never
    touched.
    """
    wear = settings.battery_wear_cost
    for _ in range(sum(1 for s in slots if s.action is Action.SELL)):
        points = _soc_forecast(
            slots, soc, settings, limits, now, until_full=until_full, bms_w=bms_w, load=load
        )
        if points is None:
            return
        levels = dict(points[1:])
        since_refill: list[PlanSlot] = []
        victim: PlanSlot | None = None
        start_level = soc
        for slot in slots:
            if slot.end <= now:
                continue
            level = levels.get(slot.end)
            before, start_level = start_level, (level if level is not None else start_level)
            if slot.action is Action.CHARGE or (level is not None and level >= 100):
                since_refill = []
                continue
            if slot.action is Action.SELL and slot.override is None:
                since_refill.append(slot)
            expected = load.get(slot.start)
            if expected is None or slot.buy is None:
                continue
            if not _house_short(slot, before, expected, settings=settings, limits=limits, now=now):
                continue
            buy = slot.buy or 0.0
            worth = [s for s in since_refill if (s.sell or 0.0) - wear < buy]
            if worth:
                victim = min(worth, key=lambda s: (s.sell or 0.0, s.start))
                break
        if victim is None:
            return
        victim.action = Action.IDLE
        victim.reasons = [r for r in victim.reasons if r != "trade_margin_ok"]
        victim.rejected.append("reserve_for_house")
        victim.power_w = clamp_setpoint(settings.normal_setpoint_w, limits)
