"""Safety evaluation (pure Python, no Home Assistant imports).

Safety has priority over financial optimisation. The evaluation never invents data:
unknown SoC is not 0 %, a missing price is not 0 EUR/kWh, a stale reading is not current.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Severity(StrEnum):
    BLOCK_ALL = "block_all"  # no active setpoints; restore normal operation
    BLOCK_TRADING = "block_trading"  # no price-driven actions; forced actions allowed
    WARNING = "warning"


DESS_OFF_STATES = {"off", "0", "disabled"}


@dataclass(frozen=True, slots=True)
class Reading:
    """A sensor value with its age. ``value`` is None when unknown/unavailable/invalid."""

    value: float | None
    age_s: float | None = None
    configured: bool = True

    @property
    def known(self) -> bool:
        return self.value is not None


@dataclass(slots=True)
class SafetyInput:
    soc: Reading
    individual_soc: list[Reading] = field(default_factory=list)
    battery_temp: Reading = field(default_factory=lambda: Reading(None, configured=False))
    grid_power: Reading = field(default_factory=lambda: Reading(None, configured=False))
    current_price_available: bool = False
    price_data_age_s: float | None = None
    dess_state: str | None = None  # raw state, None when not configured
    setpoint_entity_available: bool = False
    readback_mismatches: int = 0
    write_failures: int = 0
    limits_confirmed: bool = False
    simulation: bool = True
    release_failed: bool = False  # our setpoint is still active, restoring it failed
    # thresholds
    max_sensor_age_s: float = 300
    max_write_failures: int = 3
    min_temp_c: float = 0.0
    max_temp_c: float = 50.0
    dess_check: bool = True


@dataclass(frozen=True, slots=True)
class SafetyIssue:
    code: str
    severity: Severity
    detail: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "severity": str(self.severity), "detail": self.detail}


@dataclass(slots=True)
class SafetyResult:
    issues: list[SafetyIssue]

    @property
    def control_allowed(self) -> bool:
        return not any(i.severity is Severity.BLOCK_ALL for i in self.issues)

    @property
    def trading_allowed(self) -> bool:
        return self.control_allowed and not any(
            i.severity is Severity.BLOCK_TRADING for i in self.issues
        )

    @property
    def status(self) -> str:
        if not self.control_allowed:
            return "blocked"
        if not self.trading_allowed:
            return "trading_blocked"
        if self.issues:
            return "warning"
        return "ok"

    def codes(self) -> list[str]:
        return [i.code for i in self.issues]


def _stale(reading: Reading, max_age: float) -> bool:
    return reading.age_s is not None and reading.age_s > max_age


def evaluate(inp: SafetyInput) -> SafetyResult:
    issues: list[SafetyIssue] = []
    add = issues.append

    if not inp.soc.known:
        add(SafetyIssue("soc_unknown", Severity.BLOCK_ALL))
    elif inp.soc.value is not None and not 0 <= inp.soc.value <= 100:
        add(SafetyIssue("soc_invalid", Severity.BLOCK_ALL, f"{inp.soc.value}"))
    elif _stale(inp.soc, inp.max_sensor_age_s):
        add(SafetyIssue("soc_stale", Severity.BLOCK_ALL, f"{inp.soc.age_s:.0f}s"))

    for index, reading in enumerate(inp.individual_soc, start=1):
        if not reading.configured:
            continue
        if not reading.known or _stale(reading, inp.max_sensor_age_s):
            add(SafetyIssue("individual_soc_unavailable", Severity.BLOCK_TRADING, str(index)))

    if not inp.current_price_available:
        add(SafetyIssue("price_unavailable", Severity.BLOCK_TRADING))

    if inp.dess_check and inp.dess_state is not None:
        state = inp.dess_state.strip().lower()
        if state in ("unknown", "unavailable", ""):
            add(SafetyIssue("dess_state_unknown", Severity.WARNING))
        elif state not in DESS_OFF_STATES:
            add(SafetyIssue("dess_active", Severity.BLOCK_ALL, inp.dess_state))

    if inp.simulation and inp.release_failed:
        add(SafetyIssue("setpoint_not_restored", Severity.WARNING))

    if not inp.simulation:
        if not inp.limits_confirmed:
            add(SafetyIssue("limits_not_confirmed", Severity.BLOCK_ALL))
        if not inp.setpoint_entity_available:
            add(SafetyIssue("setpoint_entity_unavailable", Severity.BLOCK_ALL))
        if inp.write_failures >= inp.max_write_failures:
            add(SafetyIssue("write_failures", Severity.BLOCK_ALL, str(inp.write_failures)))
        if inp.readback_mismatches >= inp.max_write_failures:
            add(SafetyIssue("readback_mismatch", Severity.BLOCK_ALL, str(inp.readback_mismatches)))

    temp = inp.battery_temp
    if temp.configured:
        if not temp.known:
            add(SafetyIssue("battery_temp_unavailable", Severity.WARNING))
        elif temp.value is not None and not inp.min_temp_c <= temp.value <= inp.max_temp_c:
            add(SafetyIssue("battery_temp_out_of_range", Severity.BLOCK_TRADING, f"{temp.value}"))

    if inp.grid_power.configured and (
        not inp.grid_power.known or _stale(inp.grid_power, inp.max_sensor_age_s)
    ):
        add(SafetyIssue("grid_power_unavailable", Severity.WARNING))

    return SafetyResult(issues)
