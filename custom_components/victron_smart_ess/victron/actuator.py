"""Grid setpoint actuator for the Victron ESS.

Two methods:

* ``temporary`` (preferred): writes the Victron hub4 ``/Overrides/Setpoint`` (exposed by the
  Victron GX integration as "AC grid setpoint"). Held in RAM, never written to flash.
  Active charge/sell targets are refreshed periodically. The GX fallback timeout for an
  override that is no longer refreshed is NOT documented by Victron, so no fixed return time
  is assumed: on stop or safety block the normal setpoint is written explicitly.
  While idle the override is not refreshed. The GX then clears it (state "unknown") and
  uses its own ESS setpoint again; that is normal and not a read-back error.
* ``permanent`` (explicit opt-in): writes ``/Settings/CGwacs/AcPowerSetPoint`` (flash).
  Writes are rate limited to protect the GX flash memory.

Simulation mode never writes a target – enforced in ``apply`` as the last line of defence.
The only write possible in simulation is ``release``: handing back a setpoint that this
integration itself wrote before simulation was switched on.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceNotFound

from ..const import CONTROL_PERMANENT, PERMANENT_MIN_WRITE_INTERVAL_S

_LOGGER = logging.getLogger(__name__)

WRITE_TIMEOUT_S = 10
READBACK_GRACE_S = 15
# After read-back errors an empty override proves nothing; wait before trying again.
READBACK_RETRY_S = 300
# Timer jitter: without this margin every other refresh tick would be skipped.
REFRESH_MARGIN_S = 1
BAD_STATES = ("unavailable", "unknown", "none", "")


@dataclass(slots=True)
class ActuatorState:
    method: str
    entity_id: str | None
    desired_w: int | None = None
    written_w: int | None = None
    last_write: float | None = None
    written_since: float | None = None  # first write of the current value
    last_mismatch: float | None = None
    write_failures: int = 0
    readback_mismatches: int = 0
    readback_w: float | None = None
    last_error: str | None = None
    active: bool = False  # integration currently holds a non-idle target
    controlling: bool = False  # integration has written since start/release
    writes_total: int = 0
    history: list[dict[str, object]] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "method": self.method,
            "entity_id": self.entity_id,
            "desired_w": self.desired_w,
            "written_w": self.written_w,
            "readback_w": self.readback_w,
            "write_failures": self.write_failures,
            "readback_mismatches": self.readback_mismatches,
            "last_error": self.last_error,
            "active": self.active,
            "controlling": self.controlling,
            "writes_total": self.writes_total,
            "recent_writes": self.history[-10:],
        }


class SetpointActuator:
    def __init__(self, hass: HomeAssistant, method: str, entity_id: str | None) -> None:
        self.hass = hass
        self.state = ActuatorState(method=method, entity_id=entity_id)
        self._lock = asyncio.Lock()

    # ----------------------------------------------------------- inspection
    def entity_available(self) -> bool:
        entity_id = self.state.entity_id
        if not entity_id:
            return False
        state = self.hass.states.get(entity_id)
        # The RAM override reports "unknown" while inactive but still accepts writes.
        return state is not None and state.state != "unavailable"

    def check_readback(self, tolerance_w: int) -> None:
        """Compare the entity state with what we wrote (after a grace period)."""
        st = self.state
        if not st.entity_id or st.written_w is None or st.written_since is None:
            return
        if not st.controlling:  # released: the setpoint is no longer ours to verify
            st.readback_mismatches = 0
            return
        # Measured from the first write of this value: refreshes must not postpone the check.
        now = time.monotonic()
        if now - st.written_since < READBACK_GRACE_S:
            return
        state = self.hass.states.get(st.entity_id)
        value: float | None = None
        if state is not None and state.state.lower() not in BAD_STATES:
            try:
                value = float(state.state)
            except ValueError:
                value = None
        st.readback_w = value
        if (
            value is None
            and not st.active
            and st.method != CONTROL_PERMANENT
            and self.entity_available()
        ):
            # Idle and the GX cleared the override: it uses its own ESS setpoint again.
            if st.last_mismatch is None or now - st.last_mismatch >= READBACK_RETRY_S:
                st.readback_mismatches = 0
            return
        if value is None or abs(value - st.written_w) > tolerance_w:
            st.readback_mismatches += 1
            st.last_mismatch = now
        else:
            st.readback_mismatches = 0

    # -------------------------------------------------------------- writing
    async def apply(
        self,
        target_w: int,
        *,
        simulation: bool,
        active: bool,
        deadband_w: int,
        refresh_s: int,
        force: bool = False,
    ) -> bool:
        """Write ``target_w`` when needed. Returns True if a write happened."""
        st = self.state
        st.desired_w = target_w
        if simulation:
            return False
        now = time.monotonic()
        age = None if st.last_write is None else now - st.last_write
        changed = st.written_w is None or abs(target_w - st.written_w) > deadband_w
        if st.method == CONTROL_PERMANENT:
            due = changed and (force or age is None or age >= PERMANENT_MIN_WRITE_INTERVAL_S)
        else:
            refresh_due = active and (age is None or age >= refresh_s - REFRESH_MARGIN_S)
            due = force or changed or refresh_due or not st.controlling
        if not due:
            st.active = active
            return False
        ok = await self._write(target_w)
        if ok:
            st.active = active
            st.controlling = True
        return ok

    @property
    def release_failed(self) -> bool:
        """Our setpoint is still in place because writing the normal one failed."""
        return self.state.controlling and self.state.write_failures > 0

    def forget(self) -> None:
        """Another controller (DESS) took over: stop without writing."""
        st = self.state
        st.active = False
        st.controlling = False
        st.desired_w = None

    async def release(self, normal_w: int) -> None:
        """Hand control back: write the normal setpoint once, then stop refreshing.

        Writes only when this integration still holds the setpoint, so it is safe in
        simulation. After a failed write ``controlling`` stays set and the next call retries.
        """
        st = self.state
        st.desired_w = None
        if not st.controlling:
            st.active = False
            return
        if await self._write(normal_w):
            st.controlling = False
            st.active = False

    async def _write(self, value: int) -> bool:
        st = self.state
        if not st.entity_id:
            st.last_error = "no_entity"
            return False
        if not self.entity_available():
            st.write_failures += 1
            st.last_error = "entity_unavailable"
            return False
        async with self._lock:
            started = time.monotonic()
            try:
                async with asyncio.timeout(WRITE_TIMEOUT_S):
                    await self.hass.services.async_call(
                        "number",
                        "set_value",
                        {"entity_id": st.entity_id, "value": value},
                        blocking=True,
                    )
            except (HomeAssistantError, ServiceNotFound, TimeoutError, ValueError) as err:
                st.write_failures += 1
                st.last_error = f"write_failed: {err}"
                _LOGGER.warning("Writing %s W to %s failed: %s", value, st.entity_id, err)
                return False
        st.write_failures = 0
        st.last_error = None
        if st.written_w != value or not st.controlling or st.written_since is None:
            st.written_since = time.monotonic()
        st.written_w = value
        st.last_write = started
        st.writes_total += 1
        st.history.append({"t": time.time(), "w": value})
        del st.history[:-20]
        return True
