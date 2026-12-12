"""Solar forecast parser: a daily energy sensor (e.g. Forecast.Solar, Solcast) -> kWh.

Pure Python. A missing, non-numeric, negative or stale value is ``None`` and is never
treated as 0 kWh: the planner then keeps its normal (price-only) behaviour.
"""

from __future__ import annotations

import math

ENERGY_FACTORS: dict[str, float] = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}

# A daily forecast changes slowly, but a sensor that has not reported for this long is
# no longer trusted (for example a forecast integration that stopped updating).
SOLAR_MAX_AGE_S = 12 * 3600


def parse_solar_kwh(state: str | None, unit: str | None, age_s: float | None) -> float | None:
    """Expected solar energy in kWh, or None when unknown, invalid or stale."""
    if state is None or state.lower() in ("unknown", "unavailable", ""):
        return None
    if age_s is not None and age_s > SOLAR_MAX_AGE_S:
        return None
    factor = ENERGY_FACTORS.get(unit or "kWh")
    if factor is None:
        return None
    try:
        value = float(state) * factor
    except ValueError:
        return None
    if math.isnan(value) or value < 0:
        return None
    return value
