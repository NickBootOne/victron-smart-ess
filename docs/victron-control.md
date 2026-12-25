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
- In practice the GX clears an override that is no longer refreshed; the entity then shows
  "unknown" and the GX uses its own ESS setpoint again. The time this takes is unknown, so
  the integration does **not** rely on it to stop charging or selling.
- While idle, the normal setpoint is written once and not refreshed. An empty override is
  then normal.
- When it stops controlling (mode off, simulation, unload, blocking problem), it actively
  writes the normal setpoint back.
- If Home Assistant or the connection fails, the last value may stay active. Victron's own
  protections (SoC limits, BMS) remain in force.

**DESS.**
- Victron documents that the override cannot be used together with Dynamic ESS.
- When the DESS mode entity reports anything other than off, the integration blocks all
  control and makes no writes.

## Minimum SoC and BatteryLife

Victron itself stops discharging at the *active SoC limit*, whatever the grid setpoint is.
The ESS mode decides what that limit is:

- **Optimized (without BatteryLife):** always the minimum SoC you set on the GX.
- **Optimized (with BatteryLife):** starts at your minimum, but rises by 5 % a day while the
  battery does not get full enough (up to 80 %). It drops again once the battery reaches
  85 % and 95 %. In winter the limit can therefore end up far above your minimum.

At the limit discharging is blocked until the SoC is 3 % above it. After 24 hours the
battery is charged slowly from the grid, and when it is too far below the limit Victron
charges at high power, also in an expensive quarter. Smart ESS does not control this.

With the optional entities *Active SoC limit* and *BatteryLife state* (step 3 of the
[wizard](configuration.md)):

- the card shows when Victron blocks discharging or charges by itself, and why;
- the plan and the battery forecast do not count on energy below the active limit, and
  nothing is sold below it. The limits you set are only ever raised by this, never lowered.

An unknown or unavailable entity changes nothing.

**What can I do about it?** If the battery should be available every day, consider
*Optimized (without BatteryLife)* on the GX. Then:

- the battery can get emptier than with BatteryLife; choose a minimum SoC with the reserve
  you want;
- let the battery charge completely now and then, as its manufacturer advises, so the cells
  are balanced. See [charge until completely full](trading-strategy.md#charge-until-completely-full).

Smart ESS only reads these values. It never changes the ESS mode, the minimum SoC or
BatteryLife; that choice is yours.

## Read-back and watchdog

- **Read-back.** After a write, the setpoint entity is read back. After 15 s, a difference
  larger than `readback_tolerance_w` counts as a mismatch. An empty temporary setpoint
  counts only while charging or selling. Nothing is checked after control is released.
- **Failed writes.** A write fails after a 10 s timeout or on an error.
- **Blocking.** After `max_write_failures` (3) failed writes or read-back mismatches in a row,
  active control is blocked. A Repairs issue is created.
  If the override is empty after read-back errors, control is retried after 5 minutes.
- **Deadband.** Changes smaller than `setpoint_deadband_w` (50 W) are not written.
- **Keeping a full battery.** In a cheap quarter the setpoint follows the house, updated
  every 30 s. It is refreshed like a charge target. With the permanent setpoint only changes
  above 300 W are written, to protect the flash memory; the battery covers the difference.

## Simulation

In simulation mode the integration **never** writes a charge or sell target; this is covered
by tests. There is one exception, to stop safely: if simulation is switched on while the
integration holds the setpoint, it writes the normal setpoint once.

- If that write fails, it is retried on every update and shown as `setpoint_not_restored` on
  the card and in Repairs.
- Nothing is written when DESS is in control.
- An installation that starts in simulation never writes at all.

The card and
the entities show what *would* be written.
