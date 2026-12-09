# Victron control

The integration steers the battery only through the **ESS grid setpoint**:

- a **positive** setpoint imports from the grid (the battery charges);
- a **negative** setpoint exports to the grid (the battery discharges).

It never changes the ESS mode, the DESS mode, BMS settings or other installation settings.

## Temporary (RAM) vs permanent setpoint

| | Temporary – `/Overrides/Setpoint` (recommended) | Permanent – `/Settings/CGwacs/AcPowerSetPoint` |
|---|---|---|
| Victron GX entity | `number.<gx>_ac_grid_setpoint` (`hub4_ac_grid_setpoint`) | "Grid setpoint" (`system_ac_power_set_point`) |
| Storage | RAM only; lost on a GX reboot | Flash; survives reboots |
| Write frequency | Refreshed every `refresh_interval_s` (10 s) while active | Only on change, at most once per 60 s (to protect flash wear) |
| Fallback | See below | The last written value stays active |

**Fallback / timeout.**
- No documented timeout exists for the RAM override.
- The integration does **not** assume that the GX falls back by itself.
- When it stops controlling (mode off, simulation, unload, blocking problem), it actively
  writes the normal setpoint back.
- If Home Assistant or the connection fails, the last value may stay active. Victron's own
  protections (SoC limits, BMS) remain in force.

**DESS.**
- Victron documents that the override cannot be used together with Dynamic ESS.
- When the DESS mode entity reports anything other than off, the integration blocks all
  control and makes no writes.

## Read-back and watchdog

- **Read-back.** After a write, the setpoint entity is read back. After 15 s, a difference
  larger than `readback_tolerance_w` counts as a mismatch.
- **Failed writes.** A write fails after a 10 s timeout or on an error.
- **Blocking.** After `max_write_failures` failures (3) in a row, or a read-back mismatch,
  active control is blocked. A Repairs issue is created.
- **Deadband.** Changes smaller than `setpoint_deadband_w` (50 W) are not written.

## Simulation

In simulation mode the actuator **never** writes; this is covered by tests. The card and
the entities show what *would* be written.
