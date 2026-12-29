# Trading strategy and decisions

All decisions are made by one engine: `engine/planner.py` builds the plan and
`engine/decision.py` decides what to do now. The dashboard only shows the result of this
engine.

## Plan (every quarter, and whenever prices change)

1. Prices are turned into a buy price and a sell price per quarter by the tariff model
   (see [zonneplan-pricing.md](zonneplan-pricing.md)).
2. **Charge candidates** are the `charge_quarters` cheapest quarters of the horizon
   (default 16, which is 4 h). The horizon is a calendar day or a rolling 24 h window.
   When prices are equal, the earliest quarter wins.
3. **Sell candidates** are the `sell_quarters` most expensive sell quarters (default 4).
4. **Margin check.**
   - The cost basis is the buy price of the cheapest charge candidates that are needed to
     replace the sold energy. The highest sell price gets the cheapest energy.
   - A sell quarter is kept only when:

     ```
     sell − cost_basis / round_trip_efficiency − wear_cost ≥ min_margin
     ```

   - The `balanced` strategy also rejects a sale when it is worth more to keep the energy
     for self-use (the average future buy price).
5. **Energy-matched charging.**
   - The engine charges only the energy that the accepted sales, plus self-use, can use.
   - This is capped by `capacity × (max_charge_soc − min_sell_soc)`.
   - One expensive spike therefore cannot justify hours of charging.
6. **Solar-aware charge target** (optional, off by default). See
   [Solar-aware charging](#solar-aware-charging) below.
7. **Absolute cheap price.** A quarter at or below `absolute_charge_price` (default
   €0.14/kWh) is always a charge quarter, whatever the margin.
8. **Blocked windows** and **manual quarter overrides** (charge, sell, idle, block) are
   applied last.
9. **Power.**
   - Charging uses `charge_power_w` (8000 W). Higher tiers apply at negative prices:
     10000 W at ≤ −€0.05 and 12000 W at ≤ −€0.10.
   - Selling uses `−sell_power_w` (−5000 W).
   - Both are clamped to the installation limits.
   - A charge setpoint is a target for net grid power: the house takes its share first.
     For planning, a charge quarter puts `(charge setpoint − charge_house_load_w) × 0.25 h
     × efficiency` into the battery (`charge_house_load_w`, default 1000 W). This sets how
     many quarters are needed to reach a charge target or cover a sale, and the SoC
     forecast. The setpoint written to Victron does not change.

Every quarter records **why** it was chosen and why candidates were rejected (for example
`margin_too_low`, `better_for_self_use`, `blocked_window`). The card shows these reasons
when you click a quarter.

When a day has no charging planned, the engine also reports the main reason
(`no_charge_reason`) with the best value found and the limit it had to meet. The Planning
tab shows it above the chart.

## Solar-aware charging

How much to charge from the grid depends on how much sun the day brings. With
`solar_charging` on and a daily solar forecast configured (expected kWh today and
tomorrow, for example Forecast.Solar or Solcast), the engine sets a **grid charge target**
per day:

```
surplus = max(expected_solar_kwh − solar_daytime_use_kwh, 0)
target  = max_charge_soc − surplus / battery_capacity × 100   (never below solar_min_charge_soc)
```

- **Little sun** (winter): the target is `max_charge_soc`. The cheapest quarters needed to
  reach it are added to the plan (`charge_target_fill`), as long as charging saves at least
  `solar_fill_min_margin` compared with buying the energy later (`expected future buy
  price − buy / efficiency − wear ≥ solar_fill_min_margin`). The stricter `min_margin` does
  not apply to these quarters: winter price spreads are small. The expected price is the
  average of all later quarters that cost more than the charge quarter itself. A quarter that only breaks
  even is skipped, so once the cheap night has passed the engine does not chase the target
  at daytime prices. The battery level at the start of
  a future day is unknown and assumed empty, so the plan may show more quarters than
  needed; charging always stops at the target.
  The plan is recalculated with every change of the battery level. A quarter in which
  charging towards the target has started is finished, so a change of 1 % cannot stop and
  restart it. Reaching the target, a safety check, the BMS, or a changed mode or manual
  block still ends it right away.
- **Past midnight:** with the planning horizon on *next 24 hours* the target is planned over
  the next 24 hours, as far as prices are known, instead of per day:
  1. The cheapest quarters are added until the SoC forecast reaches the target. The forecast
     includes the household use while waiting. The target is tomorrow's once tomorrow is
     planned too, so a cheap evening leaves room for the sun of tomorrow.
  2. Where the battery would reach its floor before that (including Victron's active minimum
     SoC), the cheapest earlier quarter is added, if storing its energy costs less than what
     the house would pay by then. The house uses that energy, so it may go above
     tomorrow's target, up to the target of the day itself.

  Every quarter in the window needs [learned household use](#learned-household-use). Without
  it, or with *calendar day*, the target is planned per day. Without complete prices or a
  solar forecast for tomorrow, the window ends at midnight.
- **Sun expected** (summer): self-use charging stops at the lower target
  (`charge_target_reached`), so the solar surplus has room. The hysteresis gap
  (`max_charge_soc − restart_charge_soc`) applies below the lower target, but at most
  half the target, so charging can always start again.
- **Not limited by the target:** manual charge quarters, quarters at or below the absolute
  cheap price, and charging for a profitable sale.
- **Unknown or stale forecast** (unavailable, invalid, or not reported for 12 hours): the
  engine is never told "no sun" or "lots of sun". It plans on price only, as without this
  feature, and the card says so.

The Planning tab shows the expected sun, the target and the reason per day. A charge
quarter that stops early shows "Stops at" in its details.

| Setting | Default | Meaning |
|---|---|---|
| `solar_charging` | off | Switch the feature on (also a switch entity) |
| `solar_daytime_use_kwh` | 6 kWh | Household use while the sun shines; only solar above this fills the battery |
| `solar_min_charge_soc` | 30 % | Lowest grid charge target on a sunny day |
| `solar_fill_min_margin` | € 0.02/kWh | Minimum gain per kWh for a quarter that charges towards the target |

## Charge until completely full

Some batteries report 100 % while they still accept charge. The BMS shows when the battery
is really full: the maximum allowed charge current (CCL) drops to 0 A. The switch
`charge_until_full` uses that signal, once:

- **Switching it on does not start charging.** Charging still happens only in charge
  quarters (or with force charge, right away).
- While it is on, charge quarters ignore `max_charge_soc`, `restart_charge_soc` and the
  lower solar target. They continue, also at 100 %, until every configured CCL sensor
  reports 0 A for 2 minutes at a SoC of at least 95 %.
- Then the switch **turns itself off**, so the next charge stops at `max_charge_soc` again.
  If the charge quarters end earlier, the switch stays on for the next ones.
- **Planning:** the engine adds the cheapest quarters needed to reach 100 %, plus the
  quarters for the last phase, with the same price rule as the solar target
  (`solar_fill_min_margin`). With the planning horizon on *next 24 hours* these are the
  cheapest quarters of the next 24 hours, under the same conditions as
  [past midnight](#solar-aware-charging) above, but without needing a solar forecast.
  Otherwise the plan is made per day, and tomorrow is only planned when today is not enough.
  If prices give no reason to charge, nothing is added and the switch stays on.
- **Last phase:** the time from a SoC of 99.5 % until the BMS reports full is measured at
  every full charge. It only counts when charging reached 99.5 % from below and was not
  interrupted (a pause, a lower SoC, the switch off or a restart discard it); the last 5
  are kept. The
  planner uses the median, rounded up to whole quarters (1 to 8). Until the first
  measurement it uses 4 quarters (60 min). The card shows the planned and the last
  measured time.
- **0 A below 95 %** means that the BMS blocks charging, for example because the cells are
  too cold. Charging stops (`bms_charge_blocked`) and resumes when the BMS allows it.
- **Sensor unavailable or older than `max_sensor_age_s`:** the normal SoC limits apply.
- The integration only reads the limit. Without a configured CCL sensor the switch is
  unavailable.

## Charge power the BMS allows

The planner counts how much energy each charge quarter stores: the charge setpoint minus
the household use (`charge_house_load_w`), after conversion losses. A cold battery often
accepts less: the BMS lowers its maximum charge current (CCL). With a CCL sensor and the
battery voltage configured, the planner also caps the energy per quarter at CCL × voltage.
It then plans more quarters to reach the same target, as far as prices allow, and the SoC
forecast rises more slowly. The plan says so with the note `bms_charge_limit`.

- The setpoint itself does not change. Victron and the BMS always limit the real current.
- The limit is ignored at a SoC of 90 % or more (the BMS lowers the current on purpose
  while the battery fills up), at 0 A (the BMS blocks charging for now), and when the CCL
  or voltage sensor is unavailable or older than `max_sensor_age_s`.
- The current limit is used for the whole plan, also for tomorrow. It is read again at
  every update, so the plan follows when the battery warms up.

## Learned household use

The integration learns how much power the house uses in each quarter of the day,
separately for weekdays and weekends. It needs battery power and grid power, plus solar
and the EV charger when they are configured.

- **Measured:** household use = grid + solar − battery (AC) − EV charger. The battery
  sensor measures on the DC side, so it is converted with the one-way efficiency. The
  EV charger is left out, so charging the car does not distort the profile.
- **Learned:** every completed quarter updates its slot with a moving average. Recent
  weeks count more: after two weeks about 90 % of a change has been picked up. A slot
  without enough measurements (for example the night quarters in which the battery
  always charges) takes the average of the nearest learned slots.
- **Ready** after about 3 days of each type (three measurements in at least 75 % of the
  slots). Until then the plan works as before, and the Planning tab says how far it is.
- **Stored:** only the profile (2 × 96 quarters), about 10 KB, however long it runs. The
  button *Reset learned household use* starts over.

With `consumption_planning` on (default) and a ready profile:

- **SoC forecast:** every quarter moves the battery by `grid setpoint − (house − solar)`.
  Idle quarters drain in the evening down to `battery_floor_soc` (default 10 %, the
  Victron ESS minimum SoC) and fill with solar surplus. When Victron's active SoC limit is
  known and higher, [that limit](victron-control.md#minimum-soc-and-batterylife) counts. The floor is never higher than
  `min_sell_soc`.
- **Reserve for the house** (balanced strategy only): where the forecast shows the
  battery running down to the floor, the automatic sells since the last charge before
  that moment are checked. The cheapest one is dropped (`reserve_for_house`) when buying
  the energy back then costs more than it sold for (sell price − wear < buy price). This
  repeats until no sell is worth dropping. Manual sells are never changed.
- **Charge target:** with a 24-hour horizon the target can wait for
  [cheaper quarters after midnight](#solar-aware-charging).
- Otherwise charge planning (how many quarters) still uses `charge_house_load_w`.

## Strategies

| Strategy | Behaviour |
|---|---|
| `balanced` (default) | Trades only when it beats self-use |
| `max_trading` | Sells whenever the margin is met |
| `max_self_consumption` | Charges cheaply, keeps energy for the house, no selling |
| `cheap_charge_only` | Shown as "Charge below fixed price only". Charges only at or below `absolute_charge_price`; ignores the margin and never sells |
| `manual` | Only your manual overrides act |

## Decision (every 30 s and every quarter)

- **Charging stops** at `max_charge_soc` (95 %), unless
  [charge until completely full](#charge-until-completely-full) is on. It restarts only below
  `restart_charge_soc` (90 %). This hysteresis prevents toggling.
- **A full battery is kept in cheap quarters** (`holding_battery`). When a charge quarter
  is planned but the battery has enough energy, the grid also supplies the house. The
  setpoint follows the measured use (`grid power − battery power`), so the battery rests
  instead of emptying in the cheapest hours.
  - The setpoint is never below the normal one: solar surplus still charges the battery.
  - Outside planned charge quarters the battery supplies the house as usual.
  - More than 2 % above a lowered solar target the battery is not kept: using energy makes
    room for the sun.
  - It needs battery power and grid power. When one is not configured, unavailable or older
    than `max_sensor_age_s`, the normal setpoint is used.
- **Selling stops** at `min_sell_soc` (60 %). It restarts above `restart_sell_soc` (65 %).
- **Battery choice:** with several batteries, charging uses the highest SoC and selling
  uses the lowest SoC.
- **Mode switches:**
  - With `market_trading` off, the battery runs as normal ESS.
  - `auto_charge` and `auto_sell` disable planned charging or selling separately.
    Manual overrides still apply.
- **Force modes:**
  - Force charge and force sell end automatically after `force_max_minutes` (120), or
    when the SoC limit is reached.
  - The mode then returns to auto.
- **Outside a planned action** the normal setpoint is used (`normal_setpoint_w`, −30 W).

## Settings ranges

Every setting is validated in a single place (`engine/settings.py:validate_settings`),
whichever way you change it: the card, the entities or the service. Inconsistent
combinations are rejected, for example a restart SoC above the maximum SoC.
