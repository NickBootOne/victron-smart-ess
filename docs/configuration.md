# Configuration wizard

Everything is configured in the Home Assistant GUI under
**Settings → Devices & services → Victron Smart ESS**. You can add several instances,
for example one for each GX device.

## Steps

1. **Price source**
   - Pick one of:
     - **Zonneplan** – the quarter-hour tariff sensor of the Zonneplan ONE integration;
     - **EPEX Spot**;
     - **Generic sensor**.
   - With **Zonneplan**, the wizard checks whether Zonneplan ONE is installed, set up and
     has prices. If not, it shows what to do, with links that open HACS or the Zonneplan
     sign-in directly. Zonneplan ONE is made by another developer, so it is never installed
     without you. You can also choose a sensor yourself.
   - The matching price sensor is filled in when it is found, and checked for usable prices.
   - An optional separate sell-price sensor can be selected.
2. **Provider options** (EPEX Spot and generic only)
   - Whether the prices are market prices or consumer prices.
   - For a generic sensor, also: the attribute that holds the forecast, the start, end and
     value keys, and a scale factor.
3. **Victron GX and control method**
   - Select the GX device. Its entities are then suggested automatically.
   - Choose the control method:
     - **Temporary (RAM)** – `/Overrides/Setpoint`, recommended;
     - **Permanent** – `/Settings/CGwacs/AcPowerSetPoint`.
   - See [victron-control.md](victron-control.md).
   - Then confirm or change the setpoint, DESS-mode and ESS-mode entities.
   - Optional: the active SoC limit and the BatteryLife state, to see and take into account
     when [Victron blocks discharging](victron-control.md#minimum-soc-and-batterylife).
4. **Measurements** – battery SoC (required) and optional entities:
   - SoC of individual batteries;
   - battery, grid, PV and EV-charger power;
   - BMS charge/discharge current limits. The charge limit (CCL) is needed for
     [charge until completely full](trading-strategy.md#charge-until-completely-full); with
     several batteries, select one sensor per battery. Together with the battery voltage
     it also lets the planner count on a [lower charge power](trading-strategy.md#charge-power-the-bms-allows);
   - battery voltage and temperature;
   - grid import/export energy meters;
   - expected solar energy today and tomorrow (kWh), for example from Forecast.Solar
     or Solcast. Used by solar-aware charging (see
     [trading-strategy.md](trading-strategy.md#solar-aware-charging)).

   Each field explains what the entity is, its expected unit, where to find it, and what
   you lose without it.
5. **Installation limits**
   - Battery capacity (kWh), maximum charge and discharge power, and maximum grid import
     and export.
   - Values of `0` mean *no extra limit from this integration*.
   - The **confirmation checkbox** is required before simulation can be switched off.
6. **Review** – a table with every selected entity. Nothing is saved until you confirm.

## Validation

- **Domain and unit:** each role only accepts the expected domain and unit. For example,
  SoC must be `%`, power `W` or `kW`, and the setpoint must be a writable `number`.
- **Writable-entity conflicts:** the same writable entity cannot be used for two roles.
- **Price check:** the price sensor must provide parseable price data.
- **Control method:** the setpoint entity for the chosen method is required.

## Changing later

Use **Configure** on the integration card to repeat the same steps. The entry reloads, and
your trading settings, overrides and history are kept.

## Example (owner's installation, documentation only)

| Role | Entity |
|---|---|
| Price | `sensor.zonneplan_current_quarter_hourly_electricity_tariff` |
| Battery SoC | `sensor.garage_gx_device_dc_battery_charge` |
| Grid setpoint (RAM) | `number.gx_device_ac_grid_setpoint` |

Your entity IDs will differ. Nothing in the integration depends on these names.
