# Victron Smart ESS

*Intelligent energy management for Home Assistant.*

A Home Assistant custom integration that charges and discharges a Victron ESS battery
based on dynamic energy prices, with a full GUI setup and a dashboard card. No YAML,
template sensors, scripts or extra cards are needed.

> **Status: pre-release (`2026.12.01`).** It has been unit- and integration-tested, but
> **not yet validated on a real installation**. New installations always start in
> **simulation mode**: the plan and decisions are calculated and shown, but nothing is
> written to your Victron system until you switch simulation off yourself.

## Features

- **Guided setup.** Victron GX entities and the price sensor are detected
  automatically and you confirm them. Each entity is explained: what it is, its unit,
  whether it is required, and what you lose without it. Wrong domains or units and
  conflicting writable entities are rejected.
- **Native Zonneplan support.** Reads the Zonneplan ONE quarter-hour `forecast` directly,
  including the 10,000,000 scaling and the provider's `return_price`. EPEX Spot and any
  generic price sensor are also supported.
- **Configurable tariff model.** Provider prices or a formula with VAT, markups, energy
  tax, netting (*salderen*) up to a configurable end date, and feed-in fees or bonuses.
- **Planner.** Today and tomorrow are planned in quarter hours. It picks the cheapest
  charge quarters and the best sell quarters, and only sells when the margin beats
  round-trip efficiency and wear cost. The margin is energy-matched, so one price spike
  cannot justify hours of charging.
- **Price rules.** An absolute cheap-price rule, and higher charge power at negative prices.
- **Strategies:** balanced, maximum self-consumption, maximum trading, cheap charge only,
  and manual.
- **Control modes:** auto, normal ESS, force charge, force sell (time-limited) and off.
  Auto charge and auto sell can each be switched off separately.
- **Safety first:**
  - Unknown or stale SoC blocks control; it is never treated as 0 %.
  - Missing prices block trading; they are never treated as €0.
  - An active Victron DESS blocks this integration.
  - Write failures, setpoint read-back and battery temperature are checked.
  - Problems are reported as Repairs issues and optional notifications.
  - The normal setpoint is restored on unload.
- **Dashboard card** with Overview, Planning (interactive chart, click a quarter for the
  reasons, per-quarter overrides), Settings, History and Diagnostics tabs.
  - Each tab can also be placed as a separate card.
  - Light and dark themes; Dutch and English.

## Requirements

- Home Assistant 2026.1 or newer.
- A Victron GX device integrated in Home Assistant, for example with the core
  **Victron GX** (`victron_gx`) MQTT integration, exposing at least the battery SoC
  sensor and a writable grid setpoint `number`.
- ESS mode on the GX and **Dynamic ESS switched off** (the two cannot both control
  the grid setpoint).
- A price integration: Zonneplan ONE, EPEX Spot, or any sensor that has a forecast
  attribute.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NickBootOne&repository=victron-smart-ess&category=integration)

Or add it manually:

1. In HACS, open **⋮ → Custom repositories**.
2. Add `https://github.com/NickBootOne/victron-smart-ess` with type **Integration**.
3. Search for **Victron Smart ESS**, download it, and restart Home Assistant.

Pre-releases are only offered when *Show beta versions* is enabled for this repository in HACS.
Updates then appear under **Settings → Updates**, with release notes.

### Manual

1. Download `victron_smart_ess.zip` from the latest
   [GitHub Release](https://github.com/NickBootOne/victron-smart-ess/releases).
2. Unpack it into `<config>/custom_components/victron_smart_ess/`. The folder must contain
   `manifest.json` directly.
3. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & services → Add integration → Victron Smart ESS**.
2. Follow the wizard: **price source → GX device and control method → measurements →
   installation limits → review**. See [docs/configuration.md](docs/configuration.md).
3. Add the card: **Edit dashboard → Add card → Victron Smart ESS**. Choose the instance
   and the view in the GUI editor.
4. Watch the plan and decisions in simulation for at least a few days.
5. To control the system for real:
   - make sure the installation limits are correct and confirmed (in the integration's
     **Configure** dialog);
   - switch **Simulation** off.

Entity mapping and limits can be changed later through **Configure**. Trading settings
can be changed through the card's Settings tab, the integration's entities, or the
`victron_smart_ess.update_settings` service.

## Documentation

- [Configuration wizard](docs/configuration.md)
- [Trading strategy and decisions](docs/trading-strategy.md)
- [Zonneplan prices and tariff model](docs/zonneplan-pricing.md)
- [Victron control (RAM vs permanent setpoint)](docs/victron-control.md)
- [Safety](docs/safety.md)
- [Dashboard card](docs/dashboard.md)
- [Architecture](docs/architecture.md)
- [Adding a price provider](docs/adding-providers.md)
- [Development and releases](docs/development.md)

## Disclaimer

This software controls a battery system that is connected to the grid. Use it at your own
risk. Victron, the BMS and the protections of your electrical installation always take
precedence. Software cannot guarantee safety actions when the connection to the GX device
is lost. Check that your inverter, battery and grid connection are rated for the powers
you configure.

## License

[MIT](LICENSE)
