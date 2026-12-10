"""Tests for the setpoint actuator with a minimal fake Home Assistant (runs on any OS)."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from custom_components.victron_smart_ess.victron import actuator as module
from custom_components.victron_smart_ess.victron.actuator import SetpointActuator

ENTITY = "number.gx_device_ac_grid_setpoint"
TOLERANCE = 100


class FakeGx:
    """Records writes and reports a state, like the GX setpoint entity."""

    def __init__(self) -> None:
        self.state = "unknown"
        self.writes: list[int] = []
        self.echo = True
        self.states = SimpleNamespace(get=lambda _id: SimpleNamespace(state=self.state))
        self.services = SimpleNamespace(async_call=self._call)

    async def _call(self, _domain: str, _service: str, data: dict[str, Any], **_kw: Any) -> None:
        self.writes.append(data["value"])
        if self.echo:
            self.state = str(data["value"])


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    now = SimpleNamespace(t=1000.0)
    monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=lambda: now.t, time=lambda: 0.0))
    return now


def apply(act: SetpointActuator, watts: int, active: bool, **kw: Any) -> bool:
    args = {"simulation": False, "deadband_w": 50, "refresh_s": 10, **kw}
    return asyncio.run(act.apply(watts, active=active, **args))


def test_cleared_override_while_idle_is_not_a_mismatch(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    apply(act, -30, active=False)
    gx.state = "unknown"  # the GX clears an override that is no longer refreshed
    for _ in range(10):
        clock.t += 30
        apply(act, -30, active=False)
        act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 0
    assert gx.writes == [-30]  # idle: written once, not kept alive
    # a planned charge still starts afterwards
    assert apply(act, 8000, active=True)
    assert gx.writes[-1] == 8000


def test_cleared_override_while_charging_is_a_mismatch(clock) -> None:
    gx = FakeGx()
    gx.echo = False  # writes are accepted but never take effect
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    for _ in range(12):  # refreshed every 10 s: must not postpone the check
        apply(act, 8000, active=True)
        clock.t += 10
        act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches >= 3


def test_block_is_kept_for_a_while_after_real_mismatches(clock) -> None:
    gx = FakeGx()
    gx.echo = False
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    apply(act, 8000, active=True)
    for _ in range(3):
        clock.t += 30
        act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 3
    apply(act, -30, active=False, force=True)
    clock.t += 30
    act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 3  # an empty override proves nothing yet
    clock.t += module.READBACK_RETRY_S
    act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 0


def test_other_controller_while_idle_is_still_a_mismatch(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    apply(act, -30, active=False)
    gx.state = "5000"
    clock.t += 30
    act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 1


def test_empty_permanent_setpoint_is_a_mismatch(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "permanent", ENTITY)  # type: ignore[arg-type]
    apply(act, -30, active=False)
    gx.state = "unknown"
    clock.t += 30
    act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 1


def test_no_check_after_release(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    apply(act, 8000, active=True)
    asyncio.run(act.release(-30))
    gx.state = "2500"  # someone else controls the setpoint now
    clock.t += 60
    act.check_readback(TOLERANCE)
    assert act.state.readback_mismatches == 0


def test_every_refresh_tick_writes_despite_timer_jitter(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    for _ in range(5):
        apply(act, 8000, active=True)
        clock.t += 9.95
    assert len(gx.writes) == 5


def test_simulation_never_writes(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    apply(act, 8000, active=True, simulation=True, force=True)
    asyncio.run(act.release(-30))
    assert gx.writes == []


@pytest.mark.parametrize("method", ["temporary", "permanent"])
@pytest.mark.parametrize("target", [8000, -5000])
def test_release_hands_back_once(clock, method: str, target: int) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, method, ENTITY)  # type: ignore[arg-type]
    apply(act, target, active=True)
    clock.t += 1  # the flash rate limit must not delay stopping
    for _ in range(3):
        asyncio.run(act.release(-30))
        apply(act, target, active=True, simulation=True)
    assert gx.writes == [target, -30]


def test_failed_release_is_reported_and_retried(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "permanent", ENTITY)  # type: ignore[arg-type]
    apply(act, 8000, active=True)
    gx.state = "unavailable"
    asyncio.run(act.release(-30))
    assert act.release_failed
    assert gx.writes == [8000]
    gx.state = "8000"
    asyncio.run(act.release(-30))
    assert not act.release_failed
    assert gx.writes == [8000, -30]


def test_forget_never_writes(clock) -> None:
    gx = FakeGx()
    act = SetpointActuator(gx, "temporary", ENTITY)  # type: ignore[arg-type]
    apply(act, 8000, active=True)
    act.forget()
    asyncio.run(act.release(-30))
    assert gx.writes == [8000]
