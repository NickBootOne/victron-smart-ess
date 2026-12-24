# Safety

Safety has priority over financial optimisation. `safety/checks.py` checks every update,
and the result has one of three levels:

| Level | Effect |
|---|---|
| `block_all` | No active control; the normal setpoint is restored (unless DESS controls the setpoint, then nothing is written) |
| `block_trading` | No planned charge/sell; normal ESS behaviour |
| `warning` | Shown only |

## Checks

| Code | Level | Condition |
|---|---|---|
| `soc_unknown` / `soc_invalid` / `soc_stale` | block_all | SoC unknown, outside 0–100, or older than `max_sensor_age_s`. **It is never assumed to be 0 %** |
| `individual_soc_unavailable` | block_trading | A configured individual battery SoC is missing |
| `price_unavailable` | block_trading | No valid price for the current quarter. **It is never assumed to be €0** |
| `dess_active` | block_all | The DESS mode is not off |
| `dess_state_unknown` | warning | The DESS state cannot be read |
| `limits_not_confirmed` | block_all | The installation limits are not confirmed (active mode only) |
| `setpoint_entity_unavailable` | block_all | The setpoint entity is unavailable (active mode only) |
| `write_failures` / `readback_mismatch` | block_all | See [victron-control.md](victron-control.md) |
| `setpoint_not_restored` | warning | Simulation was switched on, but writing the normal setpoint back failed; it is retried |
| `battery_temp_out_of_range` | block_trading | Battery temperature outside the configured range |
| `battery_temp_unavailable` | warning | A configured temperature sensor is unavailable |
| `grid_power_unavailable` | warning | The grid power reading is unavailable or stale |

## Defaults that protect you

- New entries start in **simulation**.
- Simulation cannot be switched off until the installation limits are confirmed.
- Force modes stop after 120 minutes, or when the SoC limit is reached.
- "Charge until completely full" only ignores the SoC limit while the BMS charge current
  limit is known and recent. It stops when the BMS allows no more charging (0 A) and then
  switches itself off.
- On unload or reload, the normal setpoint is restored if the integration was controlling.
- Repairs notices about feed-in prices disappear by themselves once the prices are right:
  - *Zonneplan ONE needs an update*: the feed-in prices for 2027 use the old terms.
  - *Feed-in prices are missing*: automatic selling is on, but feed-in prices have been
    missing for an hour.
- Repairs issues are created for persistent problems. Notifications are optional and
  configurable per event.

## Limits of software safety

This integration cannot protect against a lost connection to the GX device, a crashed
Home Assistant, or incorrect installation limits. Victron's own settings, the BMS and the
electrical protections must be configured correctly and always take precedence.
