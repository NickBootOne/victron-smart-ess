import { describe, expect, it } from "vitest";
import { t } from "../src/localize";
import { OPTION_HELP, OPTION_LABELS, SETTINGS } from "../src/settings-schema";
import { fmtDateTime, fmtHour, fmtNumber, fmtPower, fmtPrice, fmtTime, fmtLongDate, fmtPeriodKey, fmtQuarters, labelHours, limitRows, makeLoc, roleEntity } from "../src/format";

const ISO = "2026-12-09T14:30:00+00:00"; // 15:30 in Amsterdam
const AMS = "Europe/Amsterdam";

describe("Home Assistant profile formatting", () => {
  it("English with 24-hour time shows no AM/PM", () => {
    const loc = makeLoc({ language: "en", time_format: "24" }, "en", AMS);
    expect(fmtTime(ISO, loc)).toBe("15:30");
    expect(fmtDateTime(ISO, loc)).not.toMatch(/AM|PM/i);
    expect(fmtDateTime(ISO, loc)).toContain("15:30");
    expect(fmtHour(ISO, loc)).toBe("15");
  });

  it("Dutch with 12-hour time shows a 12-hour clock", () => {
    const loc = makeLoc({ language: "nl", time_format: "12" }, "nl", AMS);
    expect(fmtTime(ISO, loc)).toMatch(/^0?3:30/);
  });

  it("follows the language when time format is 'language'", () => {
    expect(fmtTime(ISO, makeLoc({ language: "en", time_format: "language" }, "en", AMS))).toMatch(/PM/i);
    expect(fmtTime(ISO, makeLoc({ language: "nl", time_format: "language" }, "nl", AMS))).toBe("15:30");
  });

  it("uses the server time zone by default", () => {
    const loc = makeLoc({ language: "en", time_format: "24", time_zone: "server" }, "en", "UTC");
    expect(fmtTime(ISO, loc)).toBe("14:30");
  });

  it("number format follows the profile, not the language", () => {
    const en = { language: "en" as const };
    expect(fmtPrice(0.25, makeLoc({ ...en, number_format: "decimal_comma" }, "en", AMS))).toBe("€ 0,250");
    expect(fmtPrice(0.25, makeLoc({ language: "nl", number_format: "comma_decimal" }, "nl", AMS))).toBe("€ 0.250");
    expect(fmtPower(12345, makeLoc({ ...en, number_format: "decimal_comma" }, "en", AMS))).toBe("12,35 kW");
    expect(fmtNumber(1234.5, 1, "", makeLoc({ ...en, number_format: "none" }, "en", AMS))).toBe("1234.5");
    expect(fmtNumber(1234.5, 1, "", makeLoc({ ...en, number_format: "language" }, "en", AMS))).toBe("1,234.5");
  });

  it("missing locale falls back to the card language", () => {
    const loc = makeLoc(undefined, "nl", AMS);
    expect(loc.lang).toBe("nl");
    expect(fmtTime(ISO, loc)).toBe("15:30");
  });
});

describe("limitRows", () => {
  const tr = (k: string) => k;
  it("shows the BMS limits in ampere and hides an unlimited GX feed-in", () => {
    const rows = limitRows(
      {
        limits: { max_grid_import_w: 15000, max_grid_export_w: 100 },
        readings: { ccl_a: 315, bms_charge_limit_w: 16400, dcl_a: 200.5, bms_discharge_limit_w: null, max_feed_in_w: -1 },
      },
      makeLoc({ language: "nl", number_format: "language", time_format: "24" }, "nl", "Europe/Amsterdam"),
      tr,
    );
    expect(rows).toEqual([
      ["limit.import", "15 kW"],
      ["limit.export", "100 W"],
      ["limit.charge", "315 A (16,4 kW)", "charge_current_limit"],
      ["limit.discharge", "200,5 A", "discharge_current_limit"],
    ]);
  });
  it("keeps 0 A and a real GX feed-in limit visible", () => {
    expect(limitRows({ readings: { ccl_a: 0, bms_charge_limit_w: 0, max_feed_in_w: 0 } }, "en", tr)).toEqual([
      ["limit.charge", "0 A", "charge_current_limit"],
      ["limit.feed_in", "0 W", "max_feed_in"],
    ]);
  });
  it("leaves out limits that are not reported", () => {
    expect(limitRows({ limits: {}, readings: { max_feed_in_w: null } }, "en", tr)).toEqual([]);
  });
});

describe("roleEntity", () => {
  const row = (role: string, entity_id: string, state: string | null = "1") => ({ role, entity_id, state });
  it("opens the entity of a single sensor only", () => {
    const entities = [row("grid_power", "sensor.grid"), row("ccl", "sensor.a"), row("ccl", "sensor.b"), row("pv", "sensor.gone", null)];
    expect(roleEntity(entities, "grid_power")).toBe("sensor.grid");
    expect(roleEntity(entities, "ccl")).toBeUndefined();
    expect(roleEntity(entities, "pv")).toBeUndefined();
    expect(roleEntity(undefined, "grid_power")).toBeUndefined();
  });
});

describe("tab helpers", () => {
  it("formats durations of quarters per language", () => {
    expect(fmtQuarters(12, "en")).toBe("3 h");
    expect(fmtQuarters(5, "nl")).toBe("1 u 15 min");
    expect(fmtQuarters(3, "en")).toBe("45 min");
  });
  it("formats history period keys readably", () => {
    expect(fmtPeriodKey("2026-12-09", "day", "nl")).toMatch(/9 dec/);
    expect(fmtPeriodKey("2026-W49", "week", "en")).toBe("wk 49 · 2026");
    expect(fmtPeriodKey("2026-12", "month", "en")).toMatch(/Dec 2026/);
    expect(fmtPeriodKey("2026", "year", "en")).toBe("2026");
  });
  it("formats the netting end date", () => {
    expect(fmtLongDate("2027-01-01", "nl")).toBe("1 januari 2027");
    expect(fmtLongDate("not-a-date", "nl")).toBe("not-a-date");
  });
  it("spaces chart hour labels to fit", () => {
    expect(labelHours(7)).toBe(2); // 28 px per hour -> every 2 h
    expect(labelHours(3.5)).toBe(3); // 14 px per hour -> every 3 h
    expect(labelHours(1.7)).toBe(6);
  });
});

describe("strategy and planning explanations", () => {
  it("explains every strategy in both languages", () => {
    const strategy = SETTINGS.find((f) => f.key === "strategy");
    for (const option of strategy?.options ?? []) {
      expect(OPTION_LABELS[option].nl).toBeTruthy();
      expect(OPTION_HELP[option].en).toBeTruthy();
      expect(OPTION_HELP[option].nl).toBeTruthy();
    }
  });

  it("has a text for every reason the engine can report", () => {
    // keep in sync with _explain_no_charge in engine/planner.py
    const codes = [
      "above_fixed_price",
      "margin_below_minimum",
      "auto_charge_disabled",
      "charge_quarters_zero",
      "charge_blocked",
      "no_charge_candidates",
      "no_useful_charge",
    ];
    for (const c of codes) {
      for (const lang of ["en", "nl"] as const) expect(t(lang, `nocharge.${c}`)).not.toBe(`nocharge.${c}`);
    }
  });
});
