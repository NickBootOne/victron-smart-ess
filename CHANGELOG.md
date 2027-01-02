# Changelog

All notable changes. Versions use CalVer `YYYY.MM.RR` (see `CLAUDE.md`).
Each section is rendered into the GitHub release notes that Home Assistant shows in the
update dialog (`scripts/release_notes.py`). Keep the structure below.

## 2027.01.02
### Summary
EN: The History tab now shows in green or red whether the battery was cheaper than the grid.
NL: Het tabblad Historie toont nu in groen of rood of de accu voordeliger was dan het net.
### Added
- *Saved* is green when the battery was cheaper, and red when using the grid directly would have been cheaper.
- The difference in electricity cost gets the same colors from seven days of data. On a single day it stays neutral, because energy charged for the next day already counts as cost.

## 2027.01.01
### Summary
EN: The History tab now shows what the battery saved in total and lets you look back at every period.
NL: Het tabblad Historie toont nu wat de accu in totaal opleverde en laat je elke periode terugkijken.
### Highlights
- 💶 A new *Total* button adds up everything since recording started, with the start date
- 📅 The table shows the electricity cost with and without the battery for every day, week, month or year
- 👆 Tap a row to see all details of that period
### Added
- *Show more* below the table, to go back further than the last 14 periods.
### Changed
- The money columns are now first in the table, so you see them on a phone without scrolling far.

## 2026.12.27
### Summary
EN: *Charge until completely full* now also waits for cheaper hours after midnight.
NL: *Laden tot echt vol* wacht nu ook op goedkopere uren na middernacht.
### Fixed
- With *Charge until completely full* on, charging started in the expensive evening hours although the night was cheaper. With a 24-hour planning horizon it now picks the cheapest hours of the next 24 hours.
- The plan for tomorrow no longer assumes an empty battery when charging until completely full, so it contains fewer unnecessary quarters.
### Safety
- The battery can be full later than before, because charging waits for the cheapest hours. If you want it full sooner, use forced charging.

## 2026.12.26
### Summary
EN: The switches on the Overview tab now clearly show which name they belong to.
NL: Bij de schakelaars op het tabblad Overzicht zie je nu duidelijk welke naam erbij hoort.
### Fixed
- On a wider screen, a switch was so close to the next name that *Automatic selling* could seem to be on when it was off. Every switch now has its own tile.

## 2026.12.25
### Summary
EN: With a 24-hour planning horizon, charging now waits for cheaper hours after midnight.
NL: Met een planningshorizon van 24 uur wacht het laden nu op goedkopere uren na middernacht.
### Highlights
- 🌙 Charging towards the daily target picks the cheapest hours of the next 24 hours, not just of today
- 🏠 It checks first that the battery can supply your house until then, and charges a little earlier if not
### Changed
- The setting *Planning horizon* now also applies to the charge target. With *calendar day* nothing changes.
- Waiting only happens when your household use has been learned and the prices after midnight are known.
### Fixed
- On narrow phones a drop-down list in the settings no longer covers the name of the setting.
### Safety
- Waiting relies on your usual household use. The plan is recalculated all the time, so with higher use charging starts earlier.

## 2026.12.24
### Summary
EN: Charging no longer starts and stops repeatedly within a quarter.
NL: Het laden start en stopt niet meer steeds binnen een kwartier.
### Highlights
- 🔋 Once charging towards the daily target has started, the quarter is finished
### Fixed
- Charging could stop and start again several times when the battery level moved up and down by 1 %.
- When charging starts in the middle of a quarter, the plan now counts only the time that is left in it.
### Safety
- Charging still stops right away at the target, at the maximum SoC, when a safety check or the BMS intervenes, or when you switch it off.

## 2026.12.23
### Summary
EN: See when Victron itself (BatteryLife) blocks discharging or charges your battery from the grid.
NL: Zie wanneer Victron zelf (BatteryLife) het ontladen blokkeert of je accu vanuit het net laadt.
### Highlights
- 🔋 The card explains why the battery is idle or suddenly charging when Victron causes it
- 📉 The plan and the battery forecast take Victron's current minimum SoC into account
### Added
- Two optional entities: the active SoC limit and the BatteryLife state. The wizard finds them automatically.
- The active minimum SoC in the list of limits on the Overview tab.
### Changed
- Nothing is planned for sale below the minimum SoC that Victron applies at that moment.
### Safety
- These values are only read. The ESS mode, the minimum SoC and BatteryLife are never changed.
### Upgrade notes
- To use this, open Settings > Devices & services > Victron Smart ESS > Configure once and go through the steps. The two new entities are filled in for you when they are found.

## 2026.12.22
### Summary
EN: Home Assistant now warns you when feed-in prices are outdated or missing, without opening the card.
NL: Home Assistant waarschuwt je nu als terugleverprijzen verouderd zijn of ontbreken, zonder dat je de kaart opent.
### Highlights
- 🔔 A notice under Settings > Repairs when Zonneplan ONE is too old for the 2027 feed-in terms
- 💶 A notice when automatic selling is on but feed-in prices have been missing for an hour
### Added
- Both notices say what to do and disappear by themselves once the prices are right.
### Fixed
- A notice under Repairs that was solved by changing the configuration now disappears right away.

## 2026.12.21
### Summary
EN: See what your electricity would have cost without the battery, next to what it cost with it.
NL: Zie wat je stroom zonder accu had gekost, naast wat het met accu kostte.
### Highlights
- 💶 The History tab compares the electricity cost with and without the battery per day, week, month and year
- 📱 The mode buttons and the diagnostics tab fit on narrow phones
- 🇳🇱 Entity names in the diagnostics tab and the last wizard step are now shown in Dutch as well
### Added
- Electricity cost without battery, with battery and the difference, below the battery savings. Recorded from this version on.
### Changed
- The diagnostics tab shows entity states the way Home Assistant does.
### Fixed
- Mode buttons no longer run into each other on a narrow card, and long values stay inside the card.

## 2026.12.20
### Summary
EN: The setup wizard now helps you get Zonneplan ONE when you choose Zonneplan.
NL: De installatiewizard helpt je nu aan Zonneplan ONE als je voor Zonneplan kiest.
### Highlights
- 🧭 The wizard shows what is still missing for Zonneplan, with links that open HACS or the Zonneplan sign-in directly
- ✅ The right price sensor is filled in once Zonneplan ONE has prices
### Changed
- The wizard first asks for your price source and then for the price sensor.
- When a sensor has no price forecast, the message tells you which Zonneplan sensor to choose.
### Fixed
- The wizard no longer suggests a gas price or monthly cost sensor of Zonneplan ONE as the electricity price.

## 2026.12.19
### Summary
EN: Ready for the end of net metering on 1 January 2027: the battery never sells automatically at an estimated price.
NL: Klaar voor het einde van salderen op 1 januari 2027: de accu verkoopt nooit automatisch op een geschatte prijs.
### Highlights
- 💶 No automatic selling in quarters without a real feed-in price
- 🔎 The card tells you when feed-in prices are missing
- 📅 Feed-in prices for 2027 that use the old Zonneplan terms are recognised and ignored
### Changed
- With the sell price model "Provider feed-in price", a missing feed-in price now stays missing. Before, it was replaced by a formula that could be too high. Savings are not counted while that price is missing.
- Diagnostics also shows warnings about the price data.
### Safety
- A missing or outdated feed-in price can no longer start a sale.
### Upgrade notes
- Do you use Zonneplan ONE? Update it to 2026.12.1 or newer before 1 January 2027.
- Does your price source have no feed-in prices, such as EPEX Spot? After net metering ends, automatic selling only works if you choose "Formula" or "Market price" as the sell price model under Settings > Prices, or select a separate feed-in price sensor.

## 2026.12.18
### Summary
EN: A full battery is kept during the cheapest hours, so it is no longer refilled later at a higher price.
NL: Een volle accu blijft tijdens de goedkoopste uren vol, zodat hij later niet duurder hoeft bij te laden.
### Highlights
- 🔋 The house runs on cheap grid power when the battery is full in a planned charge quarter
- 💶 No more emptying in the cheapest hours and charging again right after them
- 📊 Charging that hardly saves anything is skipped more reliably
### Changed
- In a planned charge quarter with a full battery, the grid setpoint now follows the use of your house. The card shows "battery is kept: the house uses cheap grid power". This needs the battery power and grid power sensors; without them nothing changes.
- The SoC forecast shows the battery staying full in those quarters.
### Fixed
- The gain of charging towards the day's target was estimated too high, so the battery sometimes charged while it saved less than your minimum.
### Safety
- Unknown or outdated measurements never steer the setpoint: the normal setpoint is used instead. The setpoint stays within your grid limits, and solar surplus still charges the battery.

## 2026.12.17

### Summary
EN: Smarter planning that learns your household use, plus new views: battery savings, yesterday's plan versus reality, and when the battery will be full or empty.
NL: Slimmere planning die je huisverbruik leert, plus nieuwe overzichten: wat de accu bespaart, het plan van gisteren tegenover de werkelijkheid, en wanneer de accu vol of leeg is.

### Highlights
- 🏠 The integration learns your household use per weekday and quarter. The SoC forecast in the chart now goes down when the house uses the battery, and energy is kept for your own evening use instead of being sold too cheaply.
- ⏱️ The Planning tab shows when the battery is expected to be full or empty.
- 💶 New on the History tab: what the battery saved per day, week, month and year (trading, own use and battery wear), clearly marked as calculated.
- 🔍 New "Yesterday" view on the Planning tab: per quarter what was planned and what really happened, with the reason when they differ.
- 🔋 Charge quarters take into account how much current the BMS allows, and "Charge until completely full" learns how long the last phase takes.

### Added
- Learned household use (after about a week of data), shown with its status on the Planning tab.
- Expected time the battery is full or empty, under the chart.
- Battery savings section and a "Saved" column on the History tab, with a "How is this calculated?" explanation. Periods that were not fully tracked get a `*`.
- Yesterday / Today / Tomorrow / Both day switch on the Planning tab, with a planned-versus-actual review per quarter and a summary of the reasons for deviations.
- Click a past quarter to see what really happened in it.

### Changed
- When the BMS allows less charge current than your charge power (for example a cold battery), the plan counts on less energy per charge quarter and plans more quarters if prices make that worthwhile.
- "Charge until completely full" no longer plans a fixed hour for the last phase from 100 %; it uses the time measured during earlier full charges.
- The SoC forecast only counts the rest of the running quarter, so the first step of the line is more accurate.
- The day switch stays available when there are no current prices, so you can still look at yesterday.

### Safety
- Learned household use only changes the plan; the battery floor and all Victron and BMS protections stay in charge.
- Savings and the review are calculation and display only; nothing is written to Victron for them.

### Upgrade notes
- Household use is learned from the moment you update; the forecast with household use appears after about a week. Battery savings and the Yesterday view start from the update as well.

## 2026.12.16

### Summary
EN: Click a value on the card to see its graph, and see how many amperes your BMS allows.
NL: Klik op een waarde op de kaart voor de grafiek, en zie hoeveel ampère je BMS toelaat.

### Highlights
- 📈 Click a value on the Overview tab, such as grid power, state of charge or the buy price, to open the Home Assistant window with its history graph. This also works for every entity on the Diagnostics tab.
- 🔋 "Allowed charge" and "Allowed discharge" under Active limits show the BMS limits in ampere, with the power in kW when the battery voltage is known.

### Changed
- The GX feed-in limit only appears when a limit is set. "Unlimited" is no longer shown.
- A BMS charge limit of 0 A is now shown instead of hidden, so you can see that the battery accepts no more charging.
- The BMS discharge current limit accepts several sensors, for installations with more than one battery. The card shows the total.

### Upgrade notes
- Is a value missing? Check that the BMS charge (CCL) and discharge (DCL) current limits are selected: Settings → Devices & services → Victron Smart ESS → Configure.

## 2026.12.15

### Summary
EN: New switch: let the planned charge quarters charge the battery until it is completely full, once.
NL: Nieuwe schakelaar: laat de geplande laadkwartieren de accu eenmalig laden tot hij echt vol is.

### Highlights
- 🔋 New switch "Charge until completely full". The planned (cheap) quarters no longer stop at your maximum SoC, but continue until the BMS allows no more charging (0 A).
- 🔁 When the battery is full, the switch turns itself off. The next charge stops at your normal maximum again.
- ⚡ Want it right away? Combine the switch with force charge.

### Added
- Switch "Charge until completely full" on the card and as an entity. It needs the sensor with the maximum charge current your BMS allows.
- Optional notification when the battery is completely full.
- The BMS charge current limit accepts several sensors, for installations with more than one battery.

### Safety
- 0 A only counts as full at a high SoC, while charging, and when it lasts 2 minutes. At a lower SoC the card says that the BMS blocks charging.
- If the BMS sensor is unavailable or outdated, charging stops at your normal maximum SoC.

### Upgrade notes
- To use the new switch, check that "BMS charge current limit (CCL)" is selected: Settings → Devices & services → Victron Smart ESS → Configure.

## 2026.12.14

### Summary
EN: A new, clearer icon for Victron Smart ESS.
NL: Een nieuw, duidelijker icoon voor Victron Smart ESS.

### Highlights
- 🎨 New icon: a home battery with a lightning bolt and an arrow from green (cheap) to orange (expensive), on a soft blue tile. Easy to recognise in the integration list.

### Changed
- New icon in Home Assistant (Settings → Devices & services), HACS and the README.

## 2026.12.13

### Summary
EN: Planning now counts on household use while charging, so the battery really reaches its charge target at night.
NL: De planning houdt nu rekening met huisverbruik tijdens laden, zodat de accu 's nachts echt het laaddoel haalt.

### Highlights
- 🏠 While charging, the house uses part of the charge setpoint first. The plan now counts on that (1 kW by default) and plans enough cheap quarters.
- 🎯 With little sun the battery reaches its charge target in the cheap night, instead of falling a few percent short and topping up during the day.
- 📈 The SoC forecast in the chart is more realistic while charging.

### Added
- Setting "Household use while charging" on the card (Power group), default 1000 W.

### Changed
- A planned charge quarter counts on (charge setpoint − household use) going into the battery. The setpoint written to Victron does not change.

### Upgrade notes
- Check "Household use while charging" (Settings → Power on the card) and set it to your usual use at night.

## 2026.12.12

### Summary
EN: Solar-aware charging no longer charges in quarters that save nothing.
NL: Laden op zonneverwachting laadt niet meer in kwartieren die niets opleveren.

### Highlights
- 💶 On a dark day the charge target is only filled in quarters that are really cheaper than buying later: at least € 0.02 per kWh by default, after efficiency loss and wear.
- 🌙 Cheap night quarters are still used. Once the cheap night has passed, the battery is no longer topped up at daytime prices that only break even.

### Added
- Setting "Minimum gain for the charge target" on the card (Battery group). Set it to 0 for the previous behaviour.

### Fixed
- With little sun expected, the plan could charge in an expensive daytime quarter with a margin of € 0.000 to reach the day's charge target.

## 2026.12.11

### Summary
EN: Optional solar-aware charging: more grid charging on dark days, room for the sun on sunny days.
NL: Optioneel laden op zonneverwachting: meer laden uit het net op donkere dagen, ruimte voor de zon op zonnige dagen.

### Highlights
- ☀️ With a daily solar forecast (for example Forecast.Solar or Solcast), the integration sets a grid charge target per day.
- 🌥️ On a dark day it charges up to your maximum SoC in the cheapest quarters, as long as that is not more expensive than buying later. No more picking extra winter quarters by hand.
- 🌞 On a sunny day charging from the grid stops earlier, so the sun can fill the rest of the battery.
- 📋 The Planning tab shows the expected sun, the charge target and why.

### Added
- Two optional fields in the setup and Configure steps: expected solar energy today and tomorrow.
- A "Solar-aware charging" switch and three settings on the card: on/off, daytime use covered by solar, and the lowest charge target on sunny days.

### Safety
- Off by default: nothing changes until you switch it on.
- A missing, invalid or outdated forecast is never treated as "no sun" or "lots of sun": the plan then uses prices only, as before, and the card says so.
- Manual charge quarters, very cheap prices and profitable trades still charge up to the maximum SoC. All other SoC limits and installation limits keep precedence.

### Upgrade notes
- To use it: Settings → Devices & services → Victron Smart ESS → Configure, select your solar forecast sensors in the measurements step, then switch on "Solar-aware charging".

## 2026.12.10

### Summary
EN: The price chart now uses all the space it has, and picking a quarter is easy on a phone.
NL: De prijsgrafiek gebruikt nu alle beschikbare ruimte, en een kwartier kiezen gaat makkelijk op een telefoon.

### Highlights
- 📈 The price chart fills the card's full width and gets taller when there is room, for example as a single card on a dashboard.
- 👆 Tap anywhere above a quarter, or slide your finger across the chart, to pick it; you no longer have to hit a narrow bar.
- ⏩ Step to the previous or next quarter with the arrow buttons next to the selected time.

### Fixed
- The chart stayed at a fixed small width, no matter how wide the card was.

## 2026.12.09

### Summary
EN: Setup suggests the right ESS mode entity, and the dashboard shows your ESS mode.
NL: De installatie stelt de juiste ESS-modus-entiteit voor, en het dashboard toont je ESS-modus.

### Changed
- 🔎 Setup now suggests "ESS mode" instead of "ESS mode (Hub4)", and the field explains which one to choose.
- 🧭 The overview shows your Victron ESS mode under System, in your own language.

### Upgrade notes
- If you selected "ESS mode (Hub4)", you can switch to "ESS mode" under Settings → Devices & services → Victron Smart ESS → Configure. Nothing else changes; the field is only shown.

## 2026.12.08

### Summary
EN: Switching on simulation now also stops a charge or sell action that is already running.
NL: Simulatie aanzetten stopt nu ook een laad- of verkoopactie die al loopt.

### Fixed
- 🛑 When you switch on simulation during charging or selling, the normal setpoint is written back to Victron once. Before, the action could continue, especially with the permanent setpoint.

### Safety
- ⚠️ If writing the normal setpoint back fails, it is retried automatically, and you see a warning on the card and in Repairs.

## 2026.12.07

### Summary
EN: Fixes charging and selling being blocked by "setpoint feedback differs", and explains on the card why no charging is planned.
NL: Lost op dat laden en verkopen geblokkeerd werden door "terugmelding setpoint wijkt af", en legt op de kaart uit waarom er geen laden gepland is.

### Highlights
- 🔓 Control is no longer blocked when Victron clears the temporary setpoint while nothing is being charged or sold. That is normal behaviour.
- 💡 Planning now tells you why no charging is planned, for example "the best margin is € 0.066 per kWh, and your minimum is € 0.080".
- 🏷️ "Cheap charging only" is now called "Charge below fixed price only", and every strategy has a short explanation.

### Changed
- 💶 The sell margin is based on the charge quarters that are really needed, instead of the average of all charge quarters. Profitable trades are rejected less often.

### Fixed
- 📅 Netting now ends exactly at midnight local time. The first hour of 1 January 2027 was still calculated with netting.
- 🔁 The temporary setpoint is refreshed at the configured interval while charging or selling; every other refresh could be skipped.

### Safety
- 🛡️ The setpoint feedback is now checked reliably during charging and selling. After a real deviation, control stays blocked for at least 5 minutes when Victron reports no setpoint.

## 2026.12.06

### Summary
EN: Tidier Planning, Settings, History and Diagnostics tabs, and a clear explanation of the sell price before and after the end of netting in 2027.
NL: Overzichtelijkere tabbladen Planning, Instellingen, Historie en Diagnose, en een duidelijke uitleg van de terugleverprijs voor en na het einde van de saldering in 2027.

### Highlights
- 📈 The planning chart now fits your screen: no sideways scrolling and no stretched text.
- 💶 A note explains the sell price: equal to the buy price while netting is active, and the provider's feed-in price from 1 January 2027.

### Changed
- 📊 Planning: day figures are grouped into Prices and Plan; durations read as "3 h 15 min".
- ⚙️ Settings: tidier fields with the help text below, switches instead of checkboxes, and clearer group headers.
- 📅 History: the latest period as tiles, readable dates ("Wed 9 Dec"), short column headers and a fixed period column.
- 🩺 Diagnostics: clear lists instead of tiles and code text; control method and price basis in plain language.

### Fixed
- The expected margin in Planning used a decimal point regardless of your number format.
- The margin of a single quarter was labelled "Expected margin today"; it is now "Margin per kWh".
- The tab bar no longer shows a scrollbar on desktop browsers.

## 2026.12.05

### Summary
EN: A clearer overview on the dashboard card, and the active tab is readable again.
NL: Een overzichtelijker overzicht op de dashboardkaart, en het actieve tabblad is weer leesbaar.

### Changed
- 🧭 The overview is grouped into Now, Prices and plan, System and Control.
- 🔋 Capacity and available energy are shown next to the state of charge instead of in separate tiles.
- 🚦 Safety and communication are shown as status labels; active limits as a readable list.
- 🎛️ The modes are one selector bar, and the options are switches.

### Fixed
- 🏷️ The active tab no longer turns into a solid blue block; its name is visible with an underline.
- ♾️ A GX feed-in limit of -1 (Victron's "no limit") is shown as "Unlimited" instead of "-1 W".

## 2026.12.04

### Summary
EN: The dashboard card now follows your Home Assistant profile for 24-hour or 12-hour time, number format and time zone.
NL: De dashboardkaart volgt nu je Home Assistant-profiel voor 24- of 12-uursnotatie, getalnotatie en tijdzone.

### Fixed
- 🕒 Times on the card (next charge/sell, planning details and chart axis) no longer show AM/PM when your profile uses 24-hour time.
- 🔢 Prices, power and energy use the number format from your profile (decimal comma or point).
- 🌍 The "local" time zone option in your profile is respected.

## 2026.12.03

### Summary
EN: Fixes "Invalid settings: tier_power_above_limit", which blocked every settings change on installations with a maximum charge power below 12 kW.
NL: Lost de melding "Invalid settings: tier_power_above_limit" op, die elke wijziging van instellingen blokkeerde bij installaties met een maximaal laadvermogen onder 12 kW.

### Fixed
- 🐛 Settings can be changed again on installations with a lower maximum charge or discharge power.
- Charge power, negative-price charge power and sell power above your installation limits are no longer rejected; they are automatically limited to the maximum charge, discharge, import and export power you confirmed in the setup.

## 2026.12.02

### Summary
EN: Victron Smart ESS is now a regular release in HACS, with clearer update notes and its own icon.
NL: Victron Smart ESS is nu een gewone release in HACS, met overzichtelijke update-informatie en een eigen icoon.

### Highlights
- 📦 **Installs directly from HACS** – shows the version number and offers future updates automatically.
- 📝 **Clear update overview** in Home Assistant for every new version (English and Dutch).
- 🎨 **Own icon** for the integration.

### Fixed
- HACS could not install the integration ("Could not install …") when only a pre-release existed.

### Upgrade notes
- 🧪 New installations start in **simulation mode**: nothing is written to your Victron system until you switch simulation off.

## 2026.12.01

### Summary
EN: First release of Victron Smart ESS – price-aware charging and selling for Victron ESS, fully set up from the Home Assistant UI.
NL: Eerste release van Victron Smart ESS – slim laden en terugleveren op basis van energieprijzen, volledig in te stellen via de Home Assistant-interface.

### Highlights
- 🧙 **Setup wizard** detects your Victron GX and price sensor and explains every entity.
- ⚡ **Native Zonneplan ONE support**, plus EPEX Spot and any generic price sensor.
- 📈 **Smart planning** for today and tomorrow per quarter hour, with clear reasons for every decision.
- 📊 **Dashboard card** with overview, interactive planning chart, settings, history and diagnostics (Dutch and English).
- 🧪 **Starts in simulation mode** – nothing is written to your Victron system until you switch it on.

### Added
- Configurable tariff model: VAT, markups, energy tax, netting (salderen) until a set date, feed-in fees and bonus.
- Strategies (balanced, max self-consumption, max trading, cheap charge only, manual), blocked time windows and per-quarter overrides.
- Higher charge power at negative prices (10 kW ≤ −€0.05, 12 kW ≤ −€0.10), clamped to your installation limits.
- Control modes: auto, normal ESS, force charge, force sell (time-limited) and off; auto charge and auto sell can be switched off separately.
- Grid setpoint control through the temporary RAM override (recommended) or the permanent setting.
- Entities for status, prices, next actions and all settings; services; notifications; diagnostics; daily history.

### Safety
- Unknown or stale SoC, or missing prices, never count as 0 – trading is blocked instead.
- An active Victron Dynamic ESS blocks all control.
- Failed writes and setpoint read-back are checked; problems appear in **Settings → Repairs**.
- Active control requires confirmed installation limits; the normal setpoint is restored on unload.

### Upgrade notes
- 🆕 New installation: add it under **Settings → Devices & services → Add integration → Victron Smart ESS**.
