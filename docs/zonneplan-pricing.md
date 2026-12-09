# Zonneplan prices and the tariff model

## Which Zonneplan integration?

Use the **Zonneplan ONE** custom integration (`zonneplan_one`, installed through HACS).
Its quarter-hour tariff sensor carries the full price `forecast` for today and tomorrow.

The newer **Zonneplan** integration in Home Assistant core (`zonneplan`, 2026) only
exposes current, next-hour and daily low/high prices. It has no forecast attribute and no
price service, so it cannot feed a quarter-hour planner. The wizard rejects such a sensor
with *no price data*. Support will be added once core exposes the forecast.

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
- Newer Zonneplan versions provide `return_price`, which is the compensation already
  derived. It is used when the sell model is `provider_return`.
- Without `return_price`, the formula below is used as a fallback.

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
