# Victron Smart ESS

![Victron Smart ESS — battery with lightning bolt between cheap and expensive price bars](https://raw.githubusercontent.com/NickBootOne/victron-smart-ess/main/brand/icon.png)

[![CI](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/ci.yml)
[![Release](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/release.yml/badge.svg)](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/release.yml)
[![GitHub release](https://img.shields.io/github/v/release/NickBootOne/victron-smart-ess?sort=date&display_name=tag)](https://github.com/NickBootOne/victron-smart-ess/releases/latest)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)

[Nederlandse handleiding](README.nl.md) · [Documentation](docs/) · [Issues](https://github.com/NickBootOne/victron-smart-ess/issues) · [Releases](https://github.com/NickBootOne/victron-smart-ess/releases)

*Intelligent energy management for Home Assistant.* Charge and discharge a **Victron ESS** battery
based on dynamic energy prices, entirely from the Home Assistant UI: no YAML, template sensors,
scripts or extra cards. Current version: **2026.12.20**.

> [!IMPORTANT]
> Every new installation starts in **simulation mode**. The plan and decisions are calculated and
> shown, but nothing is written to your Victron system until you confirm your installation limits
> and switch simulation off yourself. The integration has been unit- and integration-tested, but
> not yet validated on many real installations.

## The dashboard card

**See your whole day at a glance, and take over whenever you want.** The Planning tab shows every
quarter hour of today and tomorrow: the price bars, which quarters charge (green) and sell
(orange), and the expected battery level. Tap any quarter to see why it was chosen, and switch it to
*Charge*, *Sell*, *Normal* or *Block* with one tap. In the example below, the 22:00–23:00 quarters
were added by hand to top up the battery at an evening dip.

![Planning tab: price chart per quarter with planned charge and sell quarters, and a manually planned charge quarter at 22:00](https://raw.githubusercontent.com/NickBootOne/victron-smart-ess/main/docs/images/planning-en.png)

<p align="center">
  <img src="https://raw.githubusercontent.com/NickBootOne/victron-smart-ess/main/docs/images/overview-en.png" alt="Overview tab: current action, state of charge, power, prices, next charge and sell, system status and controls" width="420">
</p>

The Overview tab shows what the battery is doing now and why, the next charge and sell moment, the
system status and the controls. Screenshots come from the built-in test installation with a
simulated Victron system (see [dev/README.md](dev/README.md)).

### Icon visibility

The README uses an absolute image URL so it also renders inside HACS. The integration ships its
own icon in its local brand folder, which Home Assistant shows from **2026.3** onwards (a browser or
app refresh may be needed after updating, because of image caching). Some HACS frontends still look
up list icons in the public brands repository and cannot show icons provided by a custom
integration; see [HACS issue #5171](https://github.com/hacs/integration/issues/5171). This is a HACS
frontend limitation, not a missing image. The icon is an original design, not a Victron or Home
Assistant logo.

## Features

- **Guided setup**: Victron GX entities and the price sensor are detected automatically and you
  confirm them. Every field explains what the entity is, its unit, whether it is required and what
  you lose without it. Wrong domains, wrong units and conflicting writable entities are rejected.
- **Native Zonneplan ONE support** (quarter-hour forecast, including the 10,000,000 scaling and the
  provider's feed-in `return_price`), plus **EPEX Spot** and any **generic price sensor**.
- **Configurable tariff model**: provider prices or a formula with VAT, markups, energy tax, netting
  (*salderen*) up to a configurable end date, and feed-in fees or bonus.
- **Planning per quarter hour** for today and tomorrow: cheapest charge quarters, best sell quarters,
  an energy-matched margin check (one price spike cannot justify hours of charging), an absolute
  cheap-price rule and higher charge power at negative prices.
- **Strategies**: balanced, maximum self-consumption, maximum trading, cheap charge only and manual;
  blocked time windows and per-quarter overrides.
- **Solar-aware charging** (optional): with a daily solar forecast (for example Forecast.Solar or
  Solcast) the battery is charged fuller from the grid on dark days and leaves room for the sun on
  sunny days. See [docs/trading-strategy.md](docs/trading-strategy.md#solar-aware-charging).
- **Charge until completely full** (optional switch): the planned charge quarters continue once
  until the BMS allows no more charge current (0 A), then the switch turns itself off.
- **Control modes**: auto, normal ESS, force charge, force sell (time-limited) and off. Automatic
  charging and automatic selling can be switched off separately.
- **Every decision is explained**: the card and entities show why a quarter was chosen or rejected.
- **Dashboard card** with Overview, Planning (interactive chart), Settings, History and Diagnostics
  tabs, a GUI editor, light/dark theme support and Dutch/English text.
- English and Dutch configuration, entity names and card, following Home Assistant's language.

## Safety

- Unknown or stale SoC is never treated as 0 %, missing prices never as €0: control or trading is
  blocked instead and the normal grid setpoint is restored.
- An active Victron **Dynamic ESS** blocks all control; the integration never changes DESS mode, ESS
  mode, BMS settings or other installation settings.
- Write failures and setpoint read-back are checked. Problems appear under **Settings → Repairs**
  and, optionally, as notifications.
- Force modes stop after a configurable time or when the SoC limit is reached.

Victron, the BMS and the protections of your electrical installation always take precedence.
Software cannot guarantee safety actions when the connection to the GX device is lost. Check that
your inverter, battery and grid connection are rated for the powers you configure.
See [docs/safety.md](docs/safety.md).

## Requirements

- Home Assistant **2026.1 or newer** (icon in the UI from 2026.3).
- A Victron GX device in Home Assistant, for example through the core **Victron GX** (`victron_gx`)
  MQTT integration, exposing at least the battery SoC sensor and a writable grid setpoint `number`.
- ESS mode on the GX and **Dynamic ESS switched off**.
- A price integration: **Zonneplan ONE** (HACS), **EPEX Spot**, or any sensor with a price forecast
  attribute. The Zonneplan integration in Home Assistant core has no forecast and cannot be used;
  see [docs/zonneplan-pricing.md](docs/zonneplan-pricing.md). No Zonneplan ONE yet? The setup wizard
  helps you install it.

## Installation

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NickBootOne&repository=victron-smart-ess&category=integration)

1. Open HACS → menu **⋮** → **Custom repositories**.
2. Add `https://github.com/NickBootOne/victron-smart-ess` as type **Integration**.
3. Search for **Victron Smart ESS**, open it and download it.
4. Restart Home Assistant completely.
5. Open **Settings → Devices & services → Add integration → Victron Smart ESS**.

New versions appear under **Settings → Updates**, with release notes in English and Dutch.

Manual installation: download `victron_smart_ess.zip` from the
[latest release](https://github.com/NickBootOne/victron-smart-ess/releases/latest), unpack it into
`/config/custom_components/victron_smart_ess/` (the folder must contain `manifest.json` directly)
and restart Home Assistant.

## Configuration

The wizard guides you through **price source → GX device and control method → measurements →
installation limits → review**. Nothing is saved until you confirm the review step. Entity mapping,
control method and limits can be changed later through **Configure**.
See [docs/configuration.md](docs/configuration.md).

| Control method | Victron path | Notes |
|---|---|---|
| Temporary (recommended) | `/Overrides/Setpoint` | RAM only, refreshed while active, normal setpoint written back when control stops |
| Permanent | `/Settings/CGwacs/AcPowerSetPoint` | Stored in flash; written only on change and at most once per minute |

See [docs/victron-control.md](docs/victron-control.md).

## Entities

| Type | Entities |
|---|---|
| Sensor | Current action, decision reason, responsible controller, current buy/sell price, next charge, next sell, expected margin today, target grid setpoint, planning, safety status, available battery energy, price data status |
| Binary sensor | Safety problem, active control, tomorrow's prices available |
| Number | Charge/sell quarters per day, absolute cheap charge price, minimum trading margin, round-trip efficiency, battery wear cost, maximum charge SoC, restart charging SoC, minimum sell SoC, restart selling SoC, charge setpoint, sell power, normal grid setpoint |
| Switch | Market trading, automatic charging, automatic selling, solar-aware charging, charge until completely full, simulation mode |
| Select | Control mode, trading strategy |
| Button | Recalculate, reset settings to defaults, clear manual quarter overrides |

Services: `victron_smart_ess.set_mode`, `set_slot_override`, `clear_overrides`, `recalculate` and
`update_settings`. All settings are validated in one place, whichever way you change them.

## Dashboard card

The card is bundled with the integration and registered automatically; no separate resource or
frontend repository is needed.

1. Edit your dashboard → **Add card** → search for **Victron Smart ESS**.
2. Pick the instance and the view (all tabs, or one of Overview, Planning, Settings, History,
   Diagnostics) in the GUI editor.

Click a quarter in the planning chart to see its prices, power, margin and the reasons it was chosen
or rejected; admins can set an override there. See [docs/dashboard.md](docs/dashboard.md).

## Diagnostics

Download diagnostics from the integration menu under **Settings → Devices & services**. They contain
the current plan, decision, safety issues, entity states and setpoint write history; the notify
target and location are redacted. The card's Diagnostics tab shows the same information live.

## Documentation

[Configuration](docs/configuration.md) · [Trading strategy](docs/trading-strategy.md) ·
[Zonneplan prices and tariffs](docs/zonneplan-pricing.md) · [Victron control](docs/victron-control.md) ·
[Safety](docs/safety.md) · [Dashboard card](docs/dashboard.md) · [Architecture](docs/architecture.md) ·
[Adding a price provider](docs/adding-providers.md) · [Development](docs/development.md)

## Development and releases

CI runs ruff, mypy, pytest (including Home Assistant integration tests), the frontend lint, type
check, tests and build, Hassfest and HACS validation on every push and weekly.

Versions follow **YEAR.MONTH.RELEASE_NUMBER** with two digits, for example `2026.12.02`: the last
number is the release sequence within the month (Europe/Amsterdam), not the day. Release notes are
written in [CHANGELOG.md](CHANGELOG.md) and appear in the Home Assistant/HACS update dialog.
See [docs/development.md](docs/development.md).

## License and removal

The code and the original project icon are distributed under the [MIT License](LICENSE). This is an
independent community integration, not an official Victron Energy or Home Assistant product.

To remove: delete the config entry in **Devices & services** (the normal grid setpoint is restored if
the integration was controlling), uninstall via HACS, then restart Home Assistant.
