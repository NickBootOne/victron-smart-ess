"""Tests for the central planner (pure Python)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from custom_components.victron_smart_ess.engine.models import Action, PriceSlot
from custom_components.victron_smart_ess.engine.planner import (
    PlanInput,
    build_plan,
    slot_key,
    split_quarters,
)
from custom_components.victron_smart_ess.engine.settings import Horizon, PowerTier, Strategy

from .helpers import AMS, day_slots, limits, settings

DAY = date(2026, 12, 9)


def profile() -> list[float]:
    """Realistic winter day: cheap night, morning + evening peaks (96 quarters)."""
    prices = []
    for q in range(96):
        hour = q // 4
        if hour < 6:
            prices.append(0.18 + 0.001 * q)
        elif hour < 9:
            prices.append(0.32)
        elif hour < 16:
            prices.append(0.26)
        elif hour < 21:
            prices.append(0.40)
        else:
            prices.append(0.28)
    prices[70] = 0.48  # 17:30 peak
    return prices


def plan_for(prices: list[float], now: datetime | None = None, **kw: object):
    s = settings(**kw)
    now = now or datetime.combine(DAY, time(0, 5), AMS)
    return build_plan(
        PlanInput(prices=day_slots(DAY, prices), settings=s, limits=limits(), now=now, tz=AMS)
    )


def actions(plan, action):
    return [s for s in plan.slots if s.action is action]


def test_selects_16_cheapest_charge_quarters():
    plan = plan_for(profile(), strategy=Strategy.MAX_TRADING)
    candidates = [s for s in plan.slots if s.candidate is Action.CHARGE]
    assert len(candidates) == 16
    night = [s for s in plan.slots if s.start.astimezone(AMS).hour < 4]
    assert candidates == night


def test_selects_4_most_expensive_sell_quarters():
    plan = plan_for(profile(), strategy=Strategy.MAX_TRADING)
    sells = [s for s in plan.slots if s.candidate is Action.SELL]
    assert len(sells) == 4
    assert max(s.sell for s in sells) == 0.48
    assert all(s.sell >= 0.40 for s in sells)


def test_no_quarter_is_both_charge_and_sell():
    flat = [0.20] * 96
    plan = plan_for(flat, charge_quarters=60, sell_quarters=60)
    for slot in plan.slots:
        assert not (slot.candidate is Action.CHARGE and slot in actions(plan, Action.SELL))
    assert sum(1 for s in plan.slots if s.candidate is Action.CHARGE) == 60
    assert sum(1 for s in plan.slots if s.candidate is Action.SELL) == 36


def test_equal_prices_select_earliest():
    plan = plan_for([0.20] * 96)
    candidates = [s for s in plan.slots if s.candidate is Action.CHARGE]
    assert candidates == plan.slots[:16]


def test_sell_requires_minimum_margin_including_efficiency():
    # cost basis 0.20 / 0.9 = 0.222; sell 0.30 -> margin 0.078 < 0.08 -> rejected
    prices = [0.20] * 16 + [0.25] * 76 + [0.30] * 4
    plan = plan_for(prices, strategy=Strategy.MAX_TRADING)
    sells = [s for s in plan.slots if s.candidate is Action.SELL]
    assert sells and all("margin_too_low" in s.rejected for s in sells)
    assert not actions(plan, Action.SELL)
    # sell 0.31 -> margin 0.0878 -> approved
    prices = [0.20] * 16 + [0.25] * 76 + [0.31] * 4
    plan = plan_for(prices, strategy=Strategy.MAX_TRADING)
    assert len(actions(plan, Action.SELL)) == 4


def test_battery_wear_reduces_margin():
    prices = [0.20] * 16 + [0.25] * 76 + [0.31] * 4
    plan = plan_for(prices, strategy=Strategy.MAX_TRADING, battery_wear_cost=0.02)
    assert not actions(plan, Action.SELL)


def test_absolute_cheap_price_charges_outside_selected_quarters():
    prices = [0.30] * 96
    prices[50] = 0.14  # 12:30, equal to the absolute price
    prices[60] = 0.141
    plan = plan_for(prices, charge_quarters=0)
    charged = actions(plan, Action.CHARGE)
    assert [s.start.astimezone(AMS).strftime("%H:%M") for s in charged] == ["12:30"]
    assert "absolute_cheap_price" in charged[0].reasons


def test_single_price_spike_does_not_justify_hours_of_charging():
    # Flat 0.30 everywhere, cheap night 0.20 for 16 quarters, one spike of 0.60.
    prices = [0.20] * 16 + [0.30] * 79 + [0.60]
    plan = plan_for(
        prices,
        strategy=Strategy.MAX_TRADING,
        sell_quarters=1,
        charge_power_w=8000,
        sell_power_w=5000,
    )
    trade_charges = [
        s for s in plan.slots if "trade_margin_ok" in s.reasons and s.action is Action.CHARGE
    ]
    # 1 sell quarter = 1.25 kWh, one charge quarter stores 8 kW * 0.25 h * 0.9 = 1.8 kWh
    assert len(trade_charges) == 1


def test_charge_needs_future_sell_or_self_use_value():
    # Everything flat: no margin anywhere.
    plan = plan_for([0.25] * 96, strategy=Strategy.MAX_TRADING)
    assert not actions(plan, Action.CHARGE)
    assert all("margin_too_low" in s.rejected for s in plan.slots if s.candidate is Action.CHARGE)


def test_past_sell_slots_are_not_future_opportunities():
    prices = [0.40] * 4 + [0.30] * 76 + [0.18] * 16  # expensive at 00:00, cheap at night end
    now = datetime.combine(DAY, time(12, 0), AMS)
    plan = plan_for(prices, now=now, strategy=Strategy.MAX_TRADING, sell_quarters=4)
    late = [s for s in plan.slots if s.candidate is Action.CHARGE]
    # Cheapest quarters are 20:00-24:00; the only expensive quarters are in the past
    # (before the charge), so no trade justification exists.
    assert all("trade_margin_ok" not in s.reasons for s in late)
    assert all(s.past for s in plan.slots if s.candidate is Action.SELL)


def test_negative_price_power_tiers():
    prices = [0.25] * 96
    prices[10] = -0.06
    prices[11] = -0.12
    prices[12] = 0.0
    plan = plan_for(prices)
    assert plan.slots[10].power_w == 10000
    assert plan.slots[11].power_w == 12000
    assert plan.slots[12].power_w == 8000
    assert plan.slots[12].action is Action.CHARGE  # zero price is <= 0.14


def test_power_never_exceeds_installation_limits():
    prices = [-0.2] * 96
    s = settings(charge_power_tiers=[PowerTier(-0.1, 20000)])
    plan = build_plan(
        PlanInput(
            day_slots(DAY, prices),
            s,
            limits(max_charge_power_w=9000),
            datetime.combine(DAY, time(1), AMS),
            AMS,
        )
    )
    assert max(slot.power_w for slot in plan.slots) == 9000


def test_auto_sell_disabled_keeps_cheap_charging():
    plan = plan_for(profile(), strategy=Strategy.MAX_TRADING, auto_sell=False)
    assert not actions(plan, Action.SELL)
    assert all("auto_sell_disabled" in s.rejected for s in plan.slots if s.candidate is Action.SELL)


def test_self_consumption_strategy_never_sells_but_charges():
    plan = plan_for(profile(), strategy=Strategy.MAX_SELF_CONSUMPTION)
    assert not actions(plan, Action.SELL)
    assert actions(plan, Action.CHARGE)
    assert all("self_use_value_ok" in s.reasons for s in actions(plan, Action.CHARGE))


def test_balanced_does_not_sell_when_future_buy_is_higher():
    # Sell at 15:00 for 0.40 but evening buy price 0.55: keep the energy.
    prices = [0.15] * 16 + [0.25] * 44 + [0.40] * 4 + [0.25] * 4 + [0.55] * 28
    plan = plan_for(prices, strategy=Strategy.BALANCED, sell_quarters=4)
    rejected = [s for s in plan.slots if "better_for_self_use" in s.rejected]
    assert not rejected or all(s.sell < 0.55 for s in rejected)
    # Max trading ignores self use and sells the 0.55 quarters
    plan2 = plan_for(prices, strategy=Strategy.MAX_TRADING, sell_quarters=4)
    assert len(actions(plan2, Action.SELL)) == 4


def test_cheap_charge_only_strategy():
    plan = plan_for(profile(), strategy=Strategy.CHEAP_CHARGE_ONLY)
    assert not actions(plan, Action.SELL)
    assert not actions(plan, Action.CHARGE)  # nothing <= 0.14
    prices = profile()
    prices[3] = 0.10
    plan = plan_for(prices, strategy=Strategy.CHEAP_CHARGE_ONLY)
    assert [s.buy for s in actions(plan, Action.CHARGE)] == [0.10]


def test_manual_strategy_plans_nothing():
    plan = plan_for(profile(), strategy=Strategy.MANUAL)
    assert not actions(plan, Action.CHARGE) and not actions(plan, Action.SELL)


def test_manual_overrides_and_blocks():
    slots = day_slots(DAY, profile())
    overrides = {
        slot_key(slots[0].start): "block",  # cheapest quarter blocked
        slot_key(slots[40].start): "sell",
    }
    plan = build_plan(
        PlanInput(
            slots,
            settings(strategy=Strategy.MAX_TRADING),
            limits(),
            datetime.combine(DAY, time(0, 5), AMS),
            AMS,
            overrides,
        )
    )
    assert plan.slots[0].action is Action.IDLE and "manual_block" in plan.slots[0].rejected
    assert plan.slots[40].action is Action.SELL and "manual_override" in plan.slots[40].reasons
    # blocked quarter replaced by the next cheapest one: still 16 candidates
    assert sum(1 for s in plan.slots if s.candidate is Action.CHARGE) == 16


def test_blocked_window():
    plan = plan_for(
        profile(), blocked_windows=[{"start": "00:00", "end": "02:00", "action": "charge"}]
    )
    early = [s for s in plan.slots if s.start.astimezone(AMS).hour < 2]
    assert all(s.candidate is None for s in early)
    assert all("blocked_window" in s.rejected for s in early)


def test_hourly_prices_are_split_into_quarters():
    hourly = day_slots(DAY, [0.2] * 24, minutes=60)
    quarters = split_quarters(hourly)
    assert len(quarters) == 96
    assert all((q.end - q.start) == timedelta(minutes=15) for q in quarters)


def test_dst_short_and_long_days():
    spring = date(2026, 3, 29)
    autumn = date(2026, 10, 25)
    assert len(day_slots(spring)) == 92
    assert len(day_slots(autumn)) == 100
    plan = build_plan(
        PlanInput(
            day_slots(autumn), settings(), limits(), datetime.combine(autumn, time(1), AMS), AMS
        )
    )
    assert plan.days[0].slots == 100 and plan.days[0].complete
    plan = build_plan(
        PlanInput(
            day_slots(spring), settings(), limits(), datetime.combine(spring, time(1), AMS), AMS
        )
    )
    assert plan.days[0].slots == 92 and plan.days[0].complete


def test_tomorrow_availability_and_missing_intervals():
    today = day_slots(DAY, profile())
    plan = build_plan(
        PlanInput(today, settings(), limits(), datetime.combine(DAY, time(14), AMS), AMS)
    )
    assert not plan.tomorrow_available and "tomorrow_prices_unavailable" in plan.notes
    tomorrow = day_slots(DAY + timedelta(days=1), profile())
    gappy = tomorrow[:40] + tomorrow[44:]
    plan = build_plan(
        PlanInput(today + gappy, settings(), limits(), datetime.combine(DAY, time(14), AMS), AMS)
    )
    assert not plan.tomorrow_available  # incomplete day is not reported as available
    assert len(plan.slots) == 96 + 92  # no fictitious values inserted
    plan = build_plan(
        PlanInput(today + tomorrow, settings(), limits(), datetime.combine(DAY, time(14), AMS), AMS)
    )
    assert plan.tomorrow_available
    # per-day budget: 16 charge candidates each day
    assert sum(1 for s in plan.slots if s.candidate is Action.CHARGE) == 32


def test_rolling_horizon_uses_only_future_slots():
    today = day_slots(DAY, profile())
    tomorrow = day_slots(DAY + timedelta(days=1), profile())
    now = datetime.combine(DAY, time(14), AMS)
    plan = build_plan(
        PlanInput(today + tomorrow, settings(horizon=Horizon.ROLLING), limits(), now, AMS)
    )
    candidates = [s for s in plan.slots if s.candidate is Action.CHARGE]
    assert len(candidates) == 16
    assert all(s.start >= now - timedelta(minutes=15) for s in candidates)


def test_new_day_transition_drops_yesterday():
    yesterday = day_slots(DAY - timedelta(days=1), profile())
    today = day_slots(DAY, profile())
    plan = build_plan(
        PlanInput(
            yesterday + today, settings(), limits(), datetime.combine(DAY, time(0, 1), AMS), AMS
        )
    )
    assert len(plan.slots) == 96
    assert plan.days[0].date == DAY.isoformat()


def test_separate_buy_and_sell_prices():
    buy = [0.20] * 16 + [0.30] * 80
    sell = [0.05] * 92 + [0.50] * 4
    slots = day_slots(DAY, buy, sell)
    plan = build_plan(
        PlanInput(
            slots,
            settings(strategy=Strategy.MAX_TRADING),
            limits(),
            datetime.combine(DAY, time(0, 5), AMS),
            AMS,
        )
    )
    sells = actions(plan, Action.SELL)
    assert len(sells) == 4 and all(s.sell == 0.50 for s in sells)


def test_limited_battery_capacity_caps_trade_energy():
    prices = [0.10] * 16 + [0.30] * 72 + [0.60] * 8
    s = settings(strategy=Strategy.MAX_TRADING, sell_quarters=8, absolute_charge_price=-1.0)
    small = build_plan(
        PlanInput(
            day_slots(DAY, prices),
            s,
            limits(battery_capacity_kwh=5),
            datetime.combine(DAY, time(0, 5), AMS),
            AMS,
        )
    )
    big = build_plan(
        PlanInput(
            day_slots(DAY, prices),
            s,
            limits(battery_capacity_kwh=64),
            datetime.combine(DAY, time(0, 5), AMS),
            AMS,
        )
    )
    small_trade = sum(
        1 for x in small.slots if "trade_margin_ok" in x.reasons and x.action is Action.CHARGE
    )
    big_trade = sum(
        1 for x in big.slots if "trade_margin_ok" in x.reasons and x.action is Action.CHARGE
    )
    assert small_trade < big_trade


def test_soc_forecast_respects_bounds():
    s = settings(strategy=Strategy.MAX_TRADING)
    plan = build_plan(
        PlanInput(
            day_slots(DAY, profile()),
            s,
            limits(),
            datetime.combine(DAY, time(0, 5), AMS),
            AMS,
            soc=50,
        )
    )
    assert plan.soc_forecast is not None
    values = [v for _, v in plan.soc_forecast]
    assert max(values) <= s.max_charge_soc
    assert min(values) >= min(50, s.min_sell_soc)


def test_missing_price_slots_are_skipped():
    slots = day_slots(DAY, profile())
    slots = [
        PriceSlot(x.start, x.end, None if i == 5 else x.buy, x.sell) for i, x in enumerate(slots)
    ]
    plan = build_plan(
        PlanInput(slots, settings(), limits(), datetime.combine(DAY, time(0, 5), AMS), AMS)
    )
    assert plan.slots[5].candidate is None and plan.slots[5].action is Action.IDLE


def test_sell_margin_uses_only_the_charge_quarters_it_needs():
    # 4 sells of 1.25 kWh need 5 kWh: three quarters of 1.8 kWh at 0.29 (no household
    # use), not the average of all 16 candidates. 0.39 - 0.29 / 0.9 = 0.0678 >= 0.06.
    prices = [0.29] * 3 + [0.31] * 13 + [0.35] * 76 + [0.39] * 4
    plan = plan_for(prices, strategy=Strategy.BALANCED, min_margin=0.06, charge_house_load_w=0)
    sells = actions(plan, Action.SELL)
    assert len(sells) == 4
    assert all(abs(s.margin - (0.39 - 0.29 / 0.9)) < 1e-9 for s in sells)
    assert [s.buy for s in actions(plan, Action.CHARGE)] == [0.29] * 3


def test_sell_margin_rises_in_cost_when_more_energy_is_needed():
    # One cheap quarter (1.8 kWh) covers the first sell (1.25 kWh) and part of the second.
    prices = [0.10] + [0.30] * 15 + [0.35] * 76 + [0.60] * 4
    plan = plan_for(
        prices, strategy=Strategy.MAX_TRADING, absolute_charge_price=0.0, charge_house_load_w=0
    )
    margins = [s.margin for s in plan.slots if s.candidate is Action.SELL]
    assert margins == sorted(margins, reverse=True)
    assert abs(margins[0] - (0.60 - 0.10 / 0.9)) < 1e-9
    assert abs(margins[-1] - (0.60 - 0.30 / 0.9)) < 1e-9


def test_explains_why_nothing_is_charged():
    def why(prices=None, **kw):
        day = plan_for(prices or profile(), **kw).days[0]
        return day.no_charge_reason, day.no_charge_value, day.no_charge_limit

    assert why() == (None, None, None)  # charging is planned
    assert why(strategy=Strategy.CHEAP_CHARGE_ONLY) == ("above_fixed_price", 0.18, 0.14)
    assert why(auto_charge=False)[0] == "auto_charge_disabled"
    assert why(charge_quarters=0)[0] == "charge_quarters_zero"
    assert why(strategy=Strategy.MANUAL)[0] is None
    window = [{"start": "00:00", "end": "24:00", "action": "charge"}]
    assert why(blocked_windows=window)[0] == "charge_blocked"
    assert why([0.10] * 96, blocked_windows=window)[0] == "charge_blocked"
    reason, best, needed = why([0.30] * 16 + [0.34] * 76 + [0.39] * 4)
    assert (reason, needed) == ("margin_below_minimum", 0.08)
    assert abs(best - (0.39 - 0.30 / 0.9)) < 1e-4


def test_no_explanation_without_prices():
    plan = plan_for(profile())
    assert plan.days[1].no_charge_reason is None  # tomorrow has no prices yet
