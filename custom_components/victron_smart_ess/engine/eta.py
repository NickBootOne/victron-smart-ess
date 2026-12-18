"""When the battery is expected to be full or empty (issue #24).

Pure Python. Reads the SoC forecast the planner makes for the chart, so the card and the
chart always agree.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

# Tolerance in SoC percent: the forecast is clamped exactly to its limits.
EPS = 0.5


def soc_eta(
    points: list[tuple[datetime, float]] | None,
    *,
    full_soc: float,
    empty_soc: float,
) -> dict[str, Any] | None:
    """First moment the forecast reaches ``full_soc`` or ``empty_soc``, or None.

    Only a change counts: a battery that is already full (or empty) shows when it will be
    empty (or full), if that happens within the forecast.
    """
    if not points:
        return None
    start = points[0][1]
    can_fill = start < full_soc - EPS
    can_empty = start > empty_soc + EPS
    for moment, level in points[1:]:
        if can_fill and level >= full_soc - EPS:
            return {"kind": "full", "at": moment.isoformat(), "soc": round(full_soc)}
        if can_empty and level <= empty_soc + EPS:
            return {"kind": "empty", "at": moment.isoformat(), "soc": round(empty_soc)}
    return None
