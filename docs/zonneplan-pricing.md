# Zonneplan prices and the tariff model

## Which Zonneplan integration?

Use the **Zonneplan ONE** custom integration (`zonneplan_one`, installed through HACS).
Its quarter-hour tariff sensor carries the full price `forecast` for today and tomorrow.

The **Zonneplan** integration in Home Assistant core (`zonneplan`) is not supported yet.
Its sensors have no forecast attribute, so the wizard rejects them with *no price data*.
Since Home Assistant 2026.12 it has an action, `zonneplan.get_electricity_prices`, that
returns purchase prices but no feed-in prices. See issue #10.

## How Zonneplan data is read

The Zonneplan ONE integration (`zonneplan_one`) puts a `forecast` attribute on its tariff
sensor. Victron Smart ESS reads it directly; no template sensors are needed.

- **Quarter-hour items** have these fields:
  - `start_date` and `end_date`;
  - `price_tax_included.amount` and `price_tax_excluded.amount`;
  - in newer versions also `epex_price`, `return_price` and `bonus_active`.
- **Legacy hourly items** have `datetime`, `electricity_price` and
  `electricity_price_excl_tax`. An hourly item is split into four quarters.
- **Scaling.** Amounts are integers scaled by **10,000,000**: `2500000` means
  €0.25/kWh. This was checked against the Zonneplan integration source
  (`value_factor=0.0000001`).
- **Missing data.** Items without a valid price are skipped, never set to €0. If no valid
  item is left, trading is blocked with `zonneplan_no_valid_prices`.

### Sell price

- `price_tax_excluded` is **not** what you receive for feed-in.
- Newer Zonneplan ONE versions provide `return_price`. It is used when the sell model is
  `provider_return`. Zonneplan ONE calculates it from the purchase price; your bill decides.
- **Without `return_price` the quarter has no sell price.** Nothing is sold automatically in
  it, and savings that depend on it are not counted. The card says so, and after an hour a
  notice appears under **Settings → Repairs** if automatic selling is on. The price is never
  replaced by an estimate. If your provider supplies no feed-in price, choose the `formula`
  or `market` model yourself.

### Zonneplan from 1 January 2027

Based on [Zonneplan's 2027 terms](https://www.zonneplan.nl/energie/wijzigingen-in-onze-productvoorwaarden-2027)
and the Zonneplan ONE source:

- Net metering ends. You receive the market price, and between sunrise and sunset also the
  Zonnebonus: 10 % plus the purchase surcharge, for at most 7,500 kWh per year.
- Per quarter you receive at least half of the bare purchase price, until 2030. Quarters
  with a negative market price stay negative.
- Zonneplan ONE **2026.12.1** or newer applies this in `return_price`. Older versions keep
  adding €0.02 to every quarter. Those values are recognised and ignored for 2027, and the
  card and a notice under **Settings → Repairs** ask you to update Zonneplan ONE.
- The yearly limit and the rule that a calendar month is never negative on average are not
  part of `return_price`, so the planner does not know them.

## Tariff model (Settings → Prices)

| Setting | Meaning |
|---|---|
| `buy_model` | `provider` uses the consumer price from the provider; `formula` computes it as `(market + buy_markup + energy_tax) × (1 + VAT)` |
| `sell_model` | `provider_return`, `same_as_buy`, `consumer_excl_tax`, `formula` or `market` |
| `netting_enabled` / `netting_end` | Dutch *salderingsregeling*. Up to the end date (default 2027-01-01), the sell price equals the buy price minus `sell_fee` |
| `sell_bonus_factor` | For example 1.1 for a 10 % bonus. It applies only to positive prices |
| `sell_fee`, `battery_tax_correction` | Feed-in costs, and a correction for possible future storage taxes |

Prices are handled as follows:

- Prices are kept per quarter in UTC, so DST days with 92 or 100 quarters are handled
  correctly.
- Negative prices are supported throughout.
- Check your own contract. The defaults are a reasonable starting point, but they are not
  advice for your situation.
