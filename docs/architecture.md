# Architecture

```
price entity ─┐
              ├─► providers/ (parse to RawPrice) ─► engine/tariff ─► engine/planner ─► Plan
Victron GX ───┤                                                                       │
entities      └─► coordinator readings ─► safety/checks ─► engine/decision ◄──────────┘
                                                            │
                                                            ▼
                                               victron/actuator (number.set_value)
                                                            │
                                   entities ◄── coordinator snapshot ──► websocket ──► card
```

| Layer | Home Assistant imports | Responsibility |
|---|---|---|
| `engine/` | no | Models, settings and validation, tariff, planner, decision |
| `providers/` | no | Zonneplan, EPEX Spot and generic parsers into the uniform `RawPrice` |
| `safety/` | no | Safety evaluation |
| `victron/catalog.py` | no | Entity roles: domain, units, required or optional, detection hints |
| `victron/actuator.py` | yes | Writes the setpoint, with simulation, deadband, refresh, rate limiting and read-back |
| `storage/` | yes | Versioned `Store` for settings, overrides and runtime state; daily history |
| `coordinator.py` | yes | Orchestration only (`DataUpdateCoordinator`, 30 s plus a quarter-hour timer) |
| `config_flow.py` | yes | Config flow and options flow |
| Entity platforms | yes | Thin wrappers over the coordinator and `SettingsManager` |
| `websocket_api.py` | yes | Snapshot subscription and settings commands for the card |
| `frontend/` | – | TypeScript + Lit card, rendering only |

## Configuration sources

- **ConfigEntry** (`data`/`options`, migrated with `async_migrate_entry`) holds the price
  provider, the entity mapping, the control method and the installation limits.
- **Settings Store** (`victron_smart_ess.<entry_id>`, versioned) holds trading settings,
  modes, switches, manual overrides and runtime state.
- **History Store** holds daily aggregates for at most 800 days.

All writes to the settings go through `SettingsManager.update`, which validates them and
notifies the listeners (entities and websocket subscribers).

## Multiple instances

Every entry has its own coordinator, stores and device. Services and websocket commands
accept an optional `config_entry_id` (or `entry_id`), which is needed when there is more
than one entry.
