"""Trading settings and installation limits with validation.

Defaults come from the owner's original automation. Power values are examples for
one installation and are NOT universally safe: active control is only allowed after
the user confirms the installation limits (see ``InstallationLimits.confirmed``).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from enum import StrEnum
from typing import Any


class ControlMode(StrEnum):
    AUTO = "auto"
    NORMAL_ESS = "normal_ess"
    FORCE_CHARGE = "force_charge"
    FORCE_SELL = "force_sell"
    OFF = "off"


class Strategy(StrEnum):
    MAX_SELF_CONSUMPTION = "max_self_consumption"
    BALANCED = "balanced"
    MAX_TRADING = "max_trading"
    CHEAP_CHARGE_ONLY = "cheap_charge_only"
    MANUAL = "manual"


class Horizon(StrEnum):
    CALENDAR_DAY = "calendar_day"
    ROLLING = "rolling"


class BuyModel(StrEnum):
    PROVIDER = "provider"  # all-in consumer price from the provider
    FORMULA = "formula"  # (market + markup + energy tax) * (1 + VAT)


class SellModel(StrEnum):
    PROVIDER_RETURN = "provider_return"  # provider supplied feed-in price
    SAME_AS_BUY = "same_as_buy"  # full netting
    CONSUMER_EXCL_TAX = "consumer_excl_tax"  # e.g. Zonneplan price_tax_excluded
    FORMULA = "formula"  # (market + markup) * (1 + VAT) * bonus - fee
    MARKET = "market"  # bare market price


NOTIFICATION_EVENTS: tuple[str, ...] = (
    "charge_start",
    "charge_stop",
    "sell_start",
    "sell_stop",
    "negative_price",
    "max_soc_reached",
    "battery_full",
    "min_sell_soc_reached",
    "sensor_unavailable",
    "communication_error",
    "action_blocked",
    "safety_issue",
    "recovered",
)


@dataclass(slots=True)
class PowerTier:
    """Charge power used when the buy price is at or below ``max_price``."""

    max_price: float
    power_w: int


@dataclass(slots=True)
class TariffSettings:
    buy_model: BuyModel = BuyModel.PROVIDER
    sell_model: SellModel = SellModel.PROVIDER_RETURN
    netting_enabled: bool = True  # Dutch salderingsregeling
    netting_end: str = "2027-01-01"  # first day WITHOUT netting
    vat_rate: float = 0.21
    buy_markup: float = 0.0  # EUR/kWh excl. VAT
    energy_tax: float = 0.0  # EUR/kWh excl. VAT (user must configure for formula)
    sell_markup: float = 0.0  # EUR/kWh excl. VAT
    sell_vat: bool = True
    sell_bonus_factor: float = 1.0
    sell_fee: float = 0.0  # EUR/kWh feed-in costs
    battery_tax_correction: float = 0.0  # EUR/kWh future storage tax correction


@dataclass(slots=True)
class Settings:
    # Trading strategy
    strategy: Strategy = Strategy.BALANCED
    horizon: Horizon = Horizon.CALENDAR_DAY
    charge_quarters: int = 16
    sell_quarters: int = 4
    absolute_charge_price: float = 0.14
    min_margin: float = 0.08
    round_trip_efficiency: float = 0.90
    battery_wear_cost: float = 0.0
    # Battery
    restart_charge_soc: float = 90.0
    max_charge_soc: float = 95.0
    min_sell_soc: float = 60.0
    restart_sell_soc: float = 65.0
    # Solar-aware grid charging (off by default: existing installations keep their behaviour)
    solar_charging: bool = False
    solar_daytime_use_kwh: float = 6.0  # household use while the sun shines
    solar_min_charge_soc: float = 30.0  # lowest grid charge target on a sunny day
    solar_fill_min_margin: float = 0.02  # EUR/kWh gain a charge target quarter must bring
    # One-time: charge quarters continue until the BMS allows no more current, then the
    # switch turns itself off (engine/full_charge.py)
    charge_until_full: bool = False
    # Learned household use (engine/consumption.py): SoC forecast and reserve before selling
    consumption_planning: bool = True
    battery_floor_soc: float = 10.0  # the battery does not discharge below this (ESS minimum)
    # Power (grid setpoints in W, positive = import)
    normal_setpoint_w: int = -30
    charge_power_w: int = 8000
    charge_house_load_w: int = 1000  # household use taken from the charge setpoint
    sell_power_w: int = 5000  # magnitude; setpoint becomes negative
    charge_power_tiers: list[PowerTier] = field(
        default_factory=lambda: [PowerTier(-0.05, 10000), PowerTier(-0.10, 12000)]
    )
    # Switches / mode
    control_mode: ControlMode = ControlMode.AUTO
    simulation: bool = True
    market_trading: bool = True
    auto_charge: bool = True
    auto_sell: bool = True
    # Forced action limits
    force_max_minutes: int = 120
    force_until: str | None = None  # ISO datetime while a forced action runs
    # Blocked recurring windows: [{"start": "HH:MM", "end": "HH:MM", "action": "all"}]
    blocked_windows: list[dict[str, str]] = field(default_factory=list)
    # Advanced
    max_sensor_age_s: int = 300
    refresh_interval_s: int = 10
    setpoint_deadband_w: int = 50
    readback_tolerance_w: int = 100
    dess_check: bool = True
    max_write_failures: int = 3
    battery_min_temp_c: float = 0.0
    battery_max_temp_c: float = 50.0
    # Tariff
    tariff: TariffSettings = field(default_factory=TariffSettings)
    # Notifications
    notify_target: str = ""
    notify_events: dict[str, bool] = field(
        default_factory=lambda: dict.fromkeys(NOTIFICATION_EVENTS, False)
    )

    # ------------------------------------------------------------------ helpers
    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key, value in list(data.items()):
            if isinstance(value, StrEnum):
                data[key] = str(value)
        tariff = data["tariff"]
        for key, value in list(tariff.items()):
            if isinstance(value, StrEnum):
                tariff[key] = str(value)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Settings:
        """Build settings, keeping defaults for unknown/missing keys (forward compatible)."""
        result = cls()
        if not data:
            return result
        enum_fields: dict[str, type[StrEnum]] = {
            "strategy": Strategy,
            "horizon": Horizon,
            "control_mode": ControlMode,
        }
        for f in fields(cls):
            if f.name not in data or f.name == "tariff":
                continue
            value = data[f.name]
            try:
                if f.name in enum_fields:
                    value = enum_fields[f.name](value)
                elif f.name == "charge_power_tiers":
                    value = [
                        PowerTier(float(t["max_price"]), int(t["power_w"]))
                        for t in value
                        if isinstance(t, dict)
                    ]
                elif f.name == "notify_events":
                    merged = dict.fromkeys(NOTIFICATION_EVENTS, False)
                    merged.update({k: bool(v) for k, v in dict(value).items() if k in merged})
                    value = merged
            except KeyError, TypeError, ValueError:
                continue
            setattr(result, f.name, value)
        tariff_data = data.get("tariff") or {}
        tariff = TariffSettings()
        for f in fields(TariffSettings):
            if f.name not in tariff_data:
                continue
            value = tariff_data[f.name]
            try:
                if f.name == "buy_model":
                    value = BuyModel(value)
                elif f.name == "sell_model":
                    value = SellModel(value)
            except ValueError:
                continue
            setattr(tariff, f.name, value)
        result.tariff = tariff
        return result


@dataclass(slots=True)
class InstallationLimits:
    """Hard limits of the installation, confirmed by the user in the config flow."""

    battery_capacity_kwh: float = 0.0
    max_charge_power_w: int = 0
    max_discharge_power_w: int = 0
    max_grid_import_w: int = 0
    max_grid_export_w: int = 0
    confirmed: bool = False


SETTING_RANGES: dict[str, tuple[float, float]] = {
    "charge_quarters": (0, 96),
    "sell_quarters": (0, 96),
    "absolute_charge_price": (-1.0, 1.0),
    "min_margin": (0.0, 1.0),
    "round_trip_efficiency": (0.5, 1.0),
    "battery_wear_cost": (0.0, 0.5),
    "restart_charge_soc": (0, 100),
    "max_charge_soc": (0, 100),
    "min_sell_soc": (0, 100),
    "restart_sell_soc": (0, 100),
    "solar_daytime_use_kwh": (0, 200),
    "solar_min_charge_soc": (0, 100),
    "solar_fill_min_margin": (0.0, 1.0),
    "battery_floor_soc": (0, 100),
    "normal_setpoint_w": (-10000, 10000),
    "charge_power_w": (0, 100000),
    "charge_house_load_w": (0, 50000),
    "sell_power_w": (0, 100000),
    "force_max_minutes": (5, 1440),
    "max_sensor_age_s": (30, 3600),
    "refresh_interval_s": (5, 120),
    "setpoint_deadband_w": (0, 1000),
    "readback_tolerance_w": (10, 2000),
    "max_write_failures": (1, 20),
    "battery_min_temp_c": (-30, 30),
    "battery_max_temp_c": (20, 80),
}


def validate_settings(settings: Settings, limits: InstallationLimits | None = None) -> list[str]:
    """Return a list of error keys (empty when valid). Keys are translated in the UI."""
    errors: list[str] = []
    for name, (low, high) in SETTING_RANGES.items():
        value = getattr(settings, name)
        if not isinstance(value, (int, float)) or not low <= value <= high:
            errors.append(f"out_of_range:{name}")
    if settings.restart_charge_soc > settings.max_charge_soc:
        errors.append("restart_charge_above_max")
    if settings.min_sell_soc >= settings.max_charge_soc:
        errors.append("min_sell_soc_above_max")
    if settings.restart_sell_soc < settings.min_sell_soc:
        errors.append("restart_sell_below_min")
    # Only relevant while the feature is on: an unused default must never block other
    # settings changes on installations with a low maximum charge SoC.
    if settings.solar_charging and settings.solar_min_charge_soc > settings.max_charge_soc:
        errors.append("solar_min_above_max")
    if settings.battery_min_temp_c >= settings.battery_max_temp_c:
        errors.append("temp_range_invalid")
    for tier in settings.charge_power_tiers:
        if tier.power_w < 0 or not -2.0 <= tier.max_price <= 2.0:
            errors.append("tier_invalid")
            break
    for window in settings.blocked_windows:
        if not _valid_hhmm(window.get("start")) or not _valid_hhmm(window.get("end")):
            errors.append("blocked_window_invalid")
            break
    # Powers above the installation limits are deliberately NOT errors: every setpoint is
    # clamped to the confirmed limits (engine/power.py). Rejecting them would make the
    # default negative-price tiers (10/12 kW) block every settings change on smaller
    # installations.
    if not 0 <= settings.tariff.vat_rate <= 0.5:
        errors.append("out_of_range:vat_rate")
    if not 0.5 <= settings.tariff.sell_bonus_factor <= 2.0:
        errors.append("out_of_range:sell_bonus_factor")
    return errors


def _valid_hhmm(value: object) -> bool:
    if not isinstance(value, str) or len(value) != 5 or value[2] != ":":
        return False
    try:
        hours, minutes = int(value[:2]), int(value[3:])
    except ValueError:
        return False
    return 0 <= hours <= 24 and 0 <= minutes < 60 and (hours < 24 or minutes == 0)
