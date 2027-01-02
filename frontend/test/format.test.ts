import { describe, expect, it } from "vitest";
import { aggregateHistory, aggregateSavings, costClass, costLowerEur, resultClass, reviewSlots, localDate, periodKey, priceScale, slotCategory, slotKey, yFor, floorText, limitRows } from "../src/format";
import { STRINGS, CODES } from "../src/localize";
import { SETTINGS, changePayload } from "../src/settings-schema";
import type { PlanSlot } from "../src/types";

const slot = (over: Partial<PlanSlot> = {}): PlanSlot => ({
  start: "2026-12-09T11:00:00+00:00",
  end: "2026-12-09T11:15:00+00:00",
  buy: 0.2,
  sell: 0.2,
  action: "idle",
  candidate: null,
  reasons: [],
  rejected: [],
  margin: null,
  power_w: -30,
  override: null,
  past: false,
  ...over,
});

describe("format helpers", () => {
  it("slotKey matches the backend UTC ISO format", () => {
    expect(slotKey("2026-12-09T12:00:00+01:00")).toBe("2026-12-09T11:00:00+00:00");
  });

  it("localDate respects the time zone around midnight", () => {
    expect(localDate("2026-12-09T23:30:00+00:00", "Europe/Amsterdam")).toBe("2026-12-10");
    expect(localDate("2026-12-09T22:30:00+00:00", "Europe/Amsterdam")).toBe("2026-12-09");
  });

  it("price scale includes zero and negative prices", () => {
    const scale = priceScale([slot({ buy: -0.1, sell: -0.12 }), slot({ buy: 0.4, sell: 0.3 })]);
    expect(scale.min).toBeLessThan(-0.12);
    expect(scale.max).toBeGreaterThan(0.4);
    expect(yFor(scale.max, scale, 100)).toBeCloseTo(0);
    expect(yFor(scale.min, scale, 100)).toBeCloseTo(100);
  });

  it("price scale with only positive prices starts at zero", () => {
    expect(priceScale([slot({ buy: 0.2, sell: 0.25 })]).min).toBe(0);
  });

  it("slot categories", () => {
    expect(slotCategory(slot({ action: "charge" }))).toBe("charge");
    expect(slotCategory(slot({ action: "sell" }))).toBe("sell");
    expect(slotCategory(slot({ rejected: ["manual_block"] }))).toBe("blocked");
    expect(slotCategory(slot({ candidate: "sell", rejected: ["margin_too_low"] }))).toBe("rejected");
    expect(slotCategory(slot())).toBe("idle");
  });

  it("aggregates history per week, month and year", () => {
    const days = {
      "2026-12-07": { grid_import_kwh: 1 },
      "2026-12-08": { grid_import_kwh: 2 },
      "2026-12-14": { grid_import_kwh: 4 },
      "2027-01-01": { grid_import_kwh: 8 },
    };
    expect(aggregateHistory(days, "month").map((r) => [r.key, r.values.grid_import_kwh])).toEqual([
      ["2026-12", 7],
      ["2027-01", 8],
    ]);
    expect(aggregateHistory(days, "year").length).toBe(2);
    expect(periodKey("2026-12-07", "week")).toBe("2026-W50");
    expect(periodKey("2026-12-14", "week")).toBe("2026-W51");
    expect(periodKey("2027-01-01", "week")).toBe("2026-W53");
  });
});

describe("translations", () => {
  it("every English key exists in Dutch and vice versa", () => {
    expect(Object.keys(STRINGS.nl).sort()).toEqual(Object.keys(STRINGS.en).sort());
    expect(Object.keys(CODES.nl).sort()).toEqual(Object.keys(CODES.en).sort());
  });

  it("every solar charge target reason from the engine has a text", () => {
    for (const reason of ["little_sun", "sun_expected", "solar_unknown"]) {
      for (const lang of ["en", "nl"] as const) {
        expect(STRINGS[lang][`solar.${reason}`]).toContain("{soc}");
      }
    }
    for (const c of ["charge_target_fill", "charge_target_reached", "solar_forecast_unavailable"]) {
      expect(CODES.nl[c]).toBeTruthy();
    }
  });

  it("every charge-until-full status from the engine has a text", () => {
    for (const lang of ["en", "nl"] as const) {
      for (const key of ["full.setup", "full.active", "full.unavailable", "full.bms_blocked", "full.full", "full.last", "control.charge_until_full", "solar.until_full"]) {
        expect(STRINGS[lang][key]).toBeTruthy();
      }
      for (const c of ["battery_full", "bms_charge_blocked"]) expect(CODES[lang][c]).toBeTruthy();
    }
  });

  it("solar settings are in the settings form", () => {
    const keys = SETTINGS.map((s) => s.key);
    expect(keys).toEqual(expect.arrayContaining(["solar_charging", "solar_daytime_use_kwh", "solar_min_charge_soc", "solar_fill_min_margin", "charge_house_load_w"]));
  });
});

describe("settings payloads", () => {
  it("percent fields are sent as fractions", () => {
    const eff = SETTINGS.find((s) => s.key === "round_trip_efficiency")!;
    expect(changePayload(eff, "90")).toEqual({ round_trip_efficiency: 0.9 });
  });
  it("tariff fields are nested", () => {
    const vat = SETTINGS.find((s) => s.key === "tariff.vat_rate")!;
    expect(changePayload(vat, "21")).toEqual({ tariff: { vat_rate: 0.21 } });
  });
  it("integer steps are rounded", () => {
    const q = SETTINGS.find((s) => s.key === "charge_quarters")!;
    expect(changePayload(q, "15.6")).toEqual({ charge_quarters: 16 });
  });
});

describe("reviewSlots", () => {
  it("keeps unrecorded quarters as empty slots on the time axis", () => {
    const rec = (start: string, end: string) => ({ start, end, buy: 0.2, sell: 0.2, planned_action: "idle" as const, planned_power_w: 0 });
    const slots = reviewSlots([rec("2026-12-17T00:00:00Z", "2026-12-17T00:15:00Z"), rec("2026-12-17T00:45:00Z", "2026-12-17T01:00:00Z")]);
    expect(slots.map((s) => s.action)).toEqual(["idle", "none", "none", "idle"]);
    expect(slots[1].start).toBe("2026-12-17T00:15:00.000Z");
    expect(slots[1].buy).toBeNull();
  });
});

describe("aggregateSavings", () => {
  const day = (net: number, complete = true) => ({ trading_eur: net / 2, self_use_eur: net / 2, wear_eur: 0, net_eur: net, complete });

  it("adds days per month and carries incomplete days", () => {
    const out = aggregateSavings({ "2026-12-01": day(1), "2026-12-02": day(2, false), "2027-01-01": day(4), "2026-11-30": null }, "month");
    expect(out.get("2026-12")).toMatchObject({ net_eur: 3, complete: false });
    expect(out.get("2027-01")).toMatchObject({ net_eur: 4, complete: false }); // 1 of 31 days
    const days: Record<string, ReturnType<typeof day>> = {};
    for (let d = 1; d <= 28; d++) days[`2027-02-${String(d).padStart(2, "0")}`] = day(1);
    expect(aggregateSavings(days, "month").get("2027-02")).toMatchObject({ net_eur: 28, complete: true });
    expect(aggregateSavings({ "2027-02-01": day(1) }, "day").get("2027-02-01")?.complete).toBe(true);
    expect(out.has("2026-11")).toBe(false); // a day without savings data stays unknown
  });

  it("compares the cost with and without the battery only over days that have it", () => {
    const cost = (without: number, withBattery: number) => ({ ...day(1), cost_without_eur: without, cost_with_eur: withBattery, cost_complete: true });
    const old = { ...day(1), cost_without_eur: null, cost_with_eur: null, cost_complete: false };
    const out = aggregateSavings({ "2026-12-01": old, "2026-12-02": cost(5, 3), "2026-12-03": cost(4, 4.5), "2026-11-30": day(1) }, "month");
    expect(out.get("2026-12")?.cost).toEqual({ without_eur: 9, with_eur: 7.5, complete: false, partial: true, first: "2026-12-02", days: 2 });
    expect(out.get("2026-11")?.cost).toBeNull();
    expect(aggregateSavings({ "2026-12-02": cost(5, 3) }, "day").get("2026-12-02")?.cost?.complete).toBe(true);
  });
});

describe("total over all days", () => {
  const day = (without: number | null, withBattery: number | null, complete = true) => ({
    trading_eur: 0, self_use_eur: 1, wear_eur: 0, net_eur: 1, complete,
    cost_without_eur: without, cost_with_eur: withBattery, cost_complete: without !== null && complete,
  });

  it("adds every year together and knows the start dates", () => {
    const days = { "2026-12-30": day(null, null, false), "2026-12-31": day(5, 3, false), "2027-01-01": day(4, 4.5), "2027-01-02": day(1, 0.5, false) };
    const out = aggregateSavings(days, "total", "2027-01-02");
    expect([...out.keys()]).toEqual(["total"]);
    expect(out.get("total")).toMatchObject({ net_eur: 4, first: "2026-12-30" });
    // The first and the running day are never whole days; that is not a gap.
    expect(out.get("total")?.cost).toEqual({ without_eur: 10, with_eur: 8, complete: true, partial: false, first: "2026-12-31", days: 3 });
    expect(aggregateHistory({ "2026-12-31": { a: 1 }, "2027-01-01": { a: 2 } }, "total")).toEqual([{ key: "total", values: { a: 3 } }]);
  });

  it("reports a gap between the first and the last day", () => {
    const missing = aggregateSavings({ "2026-12-31": day(5, 3), "2027-01-02": day(1, 1) }, "total").get("total");
    expect(missing).toMatchObject({ complete: false, cost: { complete: false } });
    const partly = aggregateSavings({ "2026-12-31": day(5, 3), "2027-01-01": day(2, 1, false), "2027-01-02": day(1, 1) }, "total").get("total");
    expect(partly).toMatchObject({ complete: false, cost: { complete: false } });
  });

  it("only leaves out the running day, not an incomplete last day", () => {
    const days = { "2026-12-31": day(5, 3), "2027-01-01": day(2, 1, false) };
    const total = (today: string) => aggregateSavings(days, "total", today).get("total");
    expect(total("2027-01-01")).toMatchObject({ complete: true, cost: { complete: true } });
    expect(total("2027-01-02")).toMatchObject({ complete: false, cost: { complete: false } });
    // Nothing recorded since: the days until today are a gap too.
    expect(aggregateSavings({ "2026-12-31": day(5, 3) }, "total", "2027-01-02").get("total")?.complete).toBe(false);
  });

  it("shows a difference that matches the rounded amounts", () => {
    expect(costLowerEur({ without_eur: 1.234, with_eur: 0.235 })).toBe(0.99);
    expect(costLowerEur({ without_eur: 1, with_eur: 1.5 })).toBe(-0.5);
  });
});

describe("result colors", () => {
  it("follows the amount as it is shown", () => {
    expect([0.01, 0.004, 0, -0.004, -0.01].map(resultClass)).toEqual(["pos", "", "", "", "neg"]);
  });

  it("colors the cost difference only from seven days of data", () => {
    const cost = (days: number, with_eur: number) => ({ without_eur: 5, with_eur, complete: true, partial: false, first: "2027-01-01", days });
    expect(costClass(cost(1, 9))).toBe("");
    expect(costClass(cost(6, 9))).toBe("");
    expect(costClass(cost(7, 9))).toBe("neg");
    expect(costClass(cost(7, 4))).toBe("pos");
    expect(costClass(cost(31, 5))).toBe("");
  });
});

describe("Victron minimum SoC", () => {
  const tr = (lang: "en" | "nl") => (key: string) => STRINGS[lang][key] ?? key;
  const floor = { status: "blocked", blocked: true, battery_life: true, limit_soc: 45, resume_soc: 48 };

  it("explains a blocked battery with the limits and BatteryLife", () => {
    const nl = floorText(floor, "nl", tr("nl")) ?? "";
    expect(nl).toContain("De ondergrens is nu 45 %; ontladen kan weer boven 48 %.");
    expect(nl).toContain("BatteryLife");
    expect(floorText({ ...floor, battery_life: false }, "en", tr("en"))).not.toContain("BatteryLife");
  });

  it("does not say that Victron charges by itself while Smart ESS charges", () => {
    const recharge = { ...floor, status: "recharge" };
    expect(floorText(recharge, "en", tr("en"))).toContain("not controlled by Smart ESS");
    expect(floorText(recharge, "en", tr("en"), true)).toContain("blocks discharging");
    expect(floorText(recharge, "en", tr("en"), true)).not.toContain("not controlled");
  });

  it("leaves out unknown limits and says nothing when not blocked", () => {
    const text = floorText({ ...floor, limit_soc: null, resume_soc: null }, "en", tr("en"));
    expect(text).not.toMatch(/\{|null|–/);
    expect(floorText({ ...floor, status: "ok", blocked: false }, "en", tr("en"))).toBeNull();
    expect(floorText(undefined, "en", tr("en"))).toBeNull();
  });

  it("has a text for every blocked status and shows the limit in the list", () => {
    for (const lang of ["en", "nl"] as const)
      for (const status of ["blocked", "slow_charge", "recharge"]) expect(STRINGS[lang][`floor.${status}`]).toBeTruthy();
    expect(limitRows({ discharge_floor: floor }, "en", (k) => k)).toEqual([["limit.soc_floor", "45 %", "active_soc_limit"]]);
  });
});
