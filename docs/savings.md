# Battery savings

The History tab shows what the battery saves per day, week, month and year, and in total. These are
**calculated** figures, not measured ones. The calculation lives in
`engine/savings.py` and has worked examples in `tests/test_savings.py`.

## Method

Every update (about every 30 seconds) compares the real grid cost with the cost of the
same house **without a battery**, at the prices of that moment:

- Measured grid power (import positive) and battery power are used. The battery sensor
  measures on the DC side; with the configured round-trip efficiency it is converted to
  the AC side (charging takes more, discharging delivers less).
- Without the battery the grid would carry `grid − battery (AC)`.
- Import costs the buy price, export earns the sell price. While the Dutch netting scheme
  applies, the sell price equals the buy price, so the same formula holds.

The difference is what the battery saved or cost in that interval.

### Charging today, using it tomorrow

Charging is not a result yet. What charging costs goes into the **value of the energy in
the battery**: bought grid energy, or solar export that was given up. When the battery
discharges, the result is what that discharge saves minus the average value of the energy
it used. The result therefore lands on the day the energy is used, without a loss one day
and a profit the next.

### Trading and own use

- Discharging during an executed **sell** action counts as *Trading*.
- Any other discharge (the battery supplying the house) counts as *Own use*.
- *Battery wear* is the configured wear cost per discharged kWh, shown separately.
  *Saved after wear* = trading + own use − wear.

### Electricity cost with and without the battery

Below the savings, the card shows for the same period what the electricity cost, what it
would have cost without the battery, and the difference. This uses the same two grid flows
as above, added up as plain cash flow (import cost minus feed-in revenue).

- Energy that was charged but not used yet already counts as cost. On a single day the
  difference can therefore deviate from the saving. Over a longer period that evens out.
- Battery wear is not included; it is not on the electricity bill.
- It uses the grid **power** sensor, so it can differ slightly from the cost based on the
  energy meters at the top of the tab.
- Recorded from version 2026.12.21. A period that also has older days only compares the
  days that have it, and says so.

### Looking back

- The table lists the periods, with the electricity cost without and with the battery.
  *Paid less* is the difference between those two; a negative amount means the battery made
  it more expensive. Tap a row to see its details above the table.
- **Colors:** green means the battery was cheaper, red that using the grid directly would
  have been cheaper. *Saved* is always colored. The cost difference only from seven days
  of data: energy charged today for tomorrow would otherwise make today look bad.
- **Total** adds up every recorded day and shows since when. The meter
  readings, the savings and the cost comparison can each have their own start date,
  because they were not added at the same time.
- Daily records are kept for 800 days. After that the oldest days are dropped, and the
  start date of the total moves along.

## Limits

- **Solar on the DC side (MPPT) is not supported yet.** The battery power then includes the
  solar yield, and a conversion loss is counted for charging that does not exist there. The
  MPPT power has to be measured separately first; see issue #34.

- Calculated, not measured. Rounding, meter timing and the efficiency setting all affect
  the result.
- Energy that was already in the battery when tracking began (usable energy above the
  house floor, from SoC and capacity) has no known cost. Its share of every discharge is
  left out rather than counted as a saving. The same holds for energy charged while no
  price or grid reading was available; using it still empties the battery's stored value,
  so later results keep the right cost.
- When the battery's own movement is unknown (no battery reading, or Home Assistant was
  not running for more than 5 minutes), the stored value starts over.
- A day counts as complete only when at least 98 % of it was tracked. Missing grid or
  battery power, a missing price, or a gap of more than 5 minutes (Home Assistant not
  running) is not tracked, and is never filled with 0. A week, month or year is complete
  only when every day in it is. Incomplete periods get a `*`. The
  running period says *so far*.
- Simulated actions do not change the battery, so they never count as savings. The
  battery's normal ESS behaviour in simulation mode is real and does count.
- Days recorded before this feature existed have no savings. They show `–`.
- Fixed costs (connection fees, energy tax refunds) are the same with or without a battery
  and are left out.
