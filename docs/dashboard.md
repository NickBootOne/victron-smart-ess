# Dashboard card

The card is bundled with the integration and registered automatically; you do not need to
add a separate HACS frontend repository or a dashboard resource.

## Adding the card

**Edit dashboard → Add card → search "Victron Smart ESS"**. The GUI editor offers:

| Option | Meaning |
|---|---|
| Instance | Which Victron Smart ESS entry to show. It is optional when there is only one |
| View | `full` (all tabs) or one tab: `overview`, `planning`, `settings`, `history`, `diagnostics` |
| Title | Optional title |

The equivalent YAML, for reference only:

```yaml
type: custom:victron-smart-ess-card
view: planning
```

## Tabs

- **Overview**
  - Current action, reason and controller.
  - SoC bar with the restart, minimum and maximum markers, the available and total
    energy, plus the SoC of individual batteries.
  - Under the SoC: *Expected full (90 %) at about 14:30* or *Expected empty (10 %) at
    about 22:15*, whichever comes first in the SoC forecast of the plan. Full is the charge
    limit of the next charge quarter (100 % with *Charge until really full*). Empty is the
    lowest battery SoC once household use is learned; before that only planned sells
    count, down to the minimum sell SoC. Hidden when nothing changes within the forecast
    or the SoC is unknown.
  - Also under the SoC: a note while Victron itself blocks discharging or charges from the
    grid, for example because of BatteryLife (see
    [victron-control.md](victron-control.md#minimum-soc-and-batterylife)).
  - **Now:** battery, grid, solar and EV charger power.
  - **Prices and plan:** buy and sell price, next charge and next sell, expected margin.
  - **System:** safety and communication status, and the active limits (grid import and
    export, the charge and discharge current the BMS allows, and the GX feed-in limit
    when one is set).
  - **Control:** a mode selector and switches (market trading, auto charge, auto sell,
    charge until completely full, simulation).
  - Click a value (power, SoC, price, limit, margin) to open Home Assistant's own dialog
    with the history graph. A total of several sensors has no graph of its own; open the
    separate sensors from the Diagnostics tab.
- **Planning**
  - Price chart for today, tomorrow or both. It fits the card width. Bars show the buy
    price and are colored by action: charge, sell, idle, blocked, or rejected candidate.
  - A note above the chart explains the sell price. While the Dutch netting scheme
    (*salderingsregeling*) is active, the sell price equals the buy price, so the red sell
    line lies on top of the bars. From the netting end date (default 1 January 2027) the
    configured sell price model is used, for example Zonneplan's feed-in price, and the
    line separates from the bars. Quarters after the end date already use the new price.
  - Lines show the sell price, the cheap-price threshold, the current time and the SoC
    forecast. A strip shows what was actually executed.
  - Click a quarter to see its prices, power, margin, and the reasons it was chosen or
    rejected. Admins can set a per-quarter override there. For a past quarter it also
    shows what really happened (action, average battery power, SoC at the start and end)
    and, when that differs from the plan, why (for example *minimum sell SoC reached*).
  - While household use is being learned, a note shows the progress per weekday and
    weekend. Once it is learned, *Expected household use* for today is shown with the
    day figures, and the SoC forecast follows it (see
    [Learned household use](trading-strategy.md#learned-household-use)).
  - **Yesterday** shows yesterday's plan as it was at the start of each quarter, the
    executed strip, the measured SoC line and *Quarters as planned*, with the most frequent
    reasons for the other quarters. Today's day figures show *Quarters as planned* so far.
    Only yesterday and today are kept (about 200 small records). In simulation mode no
    quarter counts as planned, because nothing was written to Victron.
  - Day figures grouped as *Prices* (average, cheapest, most expensive) and *Plan*
    (charge time, sell time, expected margin).
- **Settings** – all trading settings in groups, with help text:
  - strategy and blocked windows;
  - battery;
  - power and negative-price tiers;
  - prices and tariff;
  - advanced;
  - notifications.

  Only admins can edit them. Changes go through the same validation as the entities and
  services.
- **History**
  - Per day, week, month or year. The latest period is shown as tiles, older periods in
    a table with a fixed period column.
  - *Measured* values come from the energy meters and battery power. *Calculated* values
    are costs and revenues from the tariff model, plus battery cycles.
  - *Electricity cost with and without the battery*, and the difference, for that period.
  - *Battery savings (calculated)* for the latest period: saved after wear, trading, own
    use and battery wear, plus a *Saved* column in the table. How it is calculated, and
    its limits, is in [Battery savings](savings.md).
- **Diagnostics** – grouped lists: Victron control, last decision, safety conditions,
  price data and selected entities.
  - Versions and control method.
  - Desired, written and read-back setpoint; write failures.
  - DESS state, the current decision, active safety issues, the price source, and every
    configured entity with its state and age.
  - Copy the full snapshot as JSON. The integration's *Download diagnostics* provides a
    redacted version.

The card follows the Home Assistant theme (light/dark) and language (Dutch/English).
