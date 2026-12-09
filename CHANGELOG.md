# Changelog

All notable changes. Versions use CalVer `YYYY.MM.RR` (see `CLAUDE.md`).

## 2026.12.01

First pre-release. **Not yet validated on a real installation** – run in simulation mode first.
Updating a custom integration always requires a Home Assistant restart.

### Added
- GUI config flow with automatic detection of Victron GX and price entities, per-entity
  explanations, unit/domain validation and writable-entity conflict checks.
- Options flow to change entity mapping, control method and installation limits.
- Price providers: Zonneplan ONE (native, quarter-hour and legacy hourly forecast),
  EPEX Spot and a generic sensor with configurable attribute keys.
- Configurable tariff model (provider prices or formula, VAT, markups, energy tax, netting
  until a configurable date, sell bonus/fees).
- Central planning engine: cheapest charge quarters, best sell quarters, energy-matched
  margin check against round-trip efficiency and wear cost, absolute cheap-price rule,
  negative-price power tiers, strategies, blocked windows and per-quarter overrides.
- Decision logic with hysteresis, control modes (auto, normal ESS, force charge/sell, off),
  separate auto-charge / auto-sell switches and simulation mode.
- Safety layer: unknown/stale SoC, missing prices, DESS conflict, unconfirmed limits,
  write failures, read-back mismatch, temperature limits; Repairs issues and notifications.
- Grid setpoint actuator for the temporary RAM override (preferred) or the permanent
  setting (rate-limited), with refresh, read-back and restore on unload.
- Native entities (sensor, binary_sensor, number, switch, select, button), services,
  diagnostics with redaction, versioned storage, daily history.
- Lovelace card with Overview, Planning, Settings, History and Diagnostics tabs, per-view
  configuration, GUI editor, light/dark theme support and Dutch/English UI.
