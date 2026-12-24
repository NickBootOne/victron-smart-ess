"""Tariff model: turns provider prices (RawPrice) into buy and sell prices.

Keeping this separate from the providers and the planner means that changes in law
(e.g. the end of the Dutch *salderingsregeling* on 2027-01-01) or in supplier terms only
require a settings change, not a rewrite of the trading engine.
"""

from __future__ import annotations

from datetime import date, datetime, tzinfo

from .models import PriceSlot, RawPrice
from .settings import BuyModel, SellModel, TariffSettings


def _netting_active(tariff: TariffSettings, start: datetime, tz: tzinfo | None) -> bool:
    """``netting_end`` is a local calendar date; providers deliver UTC start times."""
    if not tariff.netting_enabled:
        return False
    try:
        end = date.fromisoformat(tariff.netting_end)
    except ValueError:
        return False
    local = start if tz is None else start.astimezone(tz)
    return local.date() < end


def buy_price(raw: RawPrice, tariff: TariffSettings) -> tuple[float | None, str]:
    """Return (buy price, basis) or (None, reason) when it cannot be determined."""
    if tariff.buy_model is BuyModel.PROVIDER:
        if raw.consumer_price is not None:
            return raw.consumer_price, "provider_all_in"
        if raw.market_price is None:
            return None, "missing"
    if raw.market_price is None:
        return None, "missing_market"
    value = (raw.market_price + tariff.buy_markup + tariff.energy_tax) * (1 + tariff.vat_rate)
    return value, "formula"


def sell_price(
    raw: RawPrice, tariff: TariffSettings, tz: tzinfo | None = None
) -> tuple[float | None, str]:
    """Return (sell price, basis). Netting overrides the sell model while active."""
    if _netting_active(tariff, raw.start, tz):
        buy, _ = buy_price(raw, tariff)
        return (None if buy is None else buy - tariff.sell_fee), "netting"
    model = tariff.sell_model
    value: float | None = None
    basis = str(model)
    if model is SellModel.SAME_AS_BUY:
        value, _ = buy_price(raw, tariff)
    elif model is SellModel.CONSUMER_EXCL_TAX:
        value = raw.consumer_price_excl_tax
    elif model is SellModel.PROVIDER_RETURN:
        # Never replaced by an estimate: that could start a sale at a price nobody pays.
        # Users without a provider price can choose the formula or market model themselves.
        if raw.return_price is None:
            return None, "missing_return"
        value = raw.return_price
    elif model is SellModel.MARKET:
        value = raw.market_price
    elif model is SellModel.FORMULA and raw.market_price is not None:
        value = _sell_formula(raw.market_price, tariff)
    if value is None:
        return None, "missing"
    return value - tariff.sell_fee - tariff.battery_tax_correction, basis


def _sell_formula(market: float, tariff: TariffSettings) -> float:
    value = market + tariff.sell_markup
    if tariff.sell_vat:
        value *= 1 + tariff.vat_rate
    if value > 0:
        value *= tariff.sell_bonus_factor
    return value


def apply_tariff(
    raw_prices: list[RawPrice], tariff: TariffSettings, tz: tzinfo | None = None
) -> list[PriceSlot]:
    slots: list[PriceSlot] = []
    for raw in raw_prices:
        buy, buy_basis = buy_price(raw, tariff)
        sell, sell_basis = sell_price(raw, tariff, tz)
        slots.append(
            PriceSlot(
                start=raw.start,
                end=raw.end,
                buy=None if buy is None else round(buy, 6),
                sell=None if sell is None else round(sell, 6),
                market=raw.market_price,
                source=raw.source,
                buy_basis=buy_basis,
                sell_basis=sell_basis,
            )
        )
    return slots
