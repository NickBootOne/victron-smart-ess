/** Pure formatting and aggregation helpers (unit tested). */

import type { DaySavings, PlanSlot, Snapshot } from "./types";

/** Home Assistant profile settings that affect formatting (hass.locale). */
export interface HaLocale {
  language?: string;
  number_format?: "language" | "system" | "comma_decimal" | "decimal_comma" | "space_comma" | "none";
  time_format?: "language" | "system" | "12" | "24";
  time_zone?: "local" | "server";
}

/** Resolved formatting context, built once per render from the HA profile. */
export interface Loc {
  /** Locale for dates/times (HA language). */
  lang: string;
  /** Locale for numbers; undefined = browser default ("system"). */
  numberLocale: string | undefined;
  grouping: boolean;
  /** undefined = whatever the language uses. */
  hourCycle: "h12" | "h23" | undefined;
  timeZone: string;
}

function systemHourCycle(): "h12" | "h23" {
  const cycle = new Intl.DateTimeFormat(undefined, { hour: "numeric" }).resolvedOptions().hourCycle;
  return cycle === "h11" || cycle === "h12" ? "h12" : "h23";
}

/** Same mapping as the Home Assistant frontend for number_format, time_format and time_zone. */
export function makeLoc(locale: HaLocale | undefined, fallbackLang: string, serverTimeZone: string): Loc {
  const lang = locale?.language || fallbackLang || "en";
  const numberLocales: Record<string, string | undefined> = {
    language: lang,
    system: undefined,
    comma_decimal: "en-US",
    decimal_comma: "de",
    space_comma: "fr",
    none: lang,
  };
  const nf = locale?.number_format ?? "language";
  const tf = locale?.time_format ?? "language";
  let hourCycle: Loc["hourCycle"];
  if (tf === "12") hourCycle = "h12";
  else if (tf === "24") hourCycle = "h23";
  else if (tf === "system") hourCycle = systemHourCycle();
  const timeZone =
    locale?.time_zone === "local" ? Intl.DateTimeFormat().resolvedOptions().timeZone : serverTimeZone;
  return {
    lang,
    numberLocale: nf in numberLocales ? numberLocales[nf] : lang,
    grouping: nf !== "none",
    hourCycle,
    timeZone: timeZone || serverTimeZone,
  };
}

/** Accepts a plain language string (tests, defaults) or a resolved Loc. */
function asLoc(loc: Loc | string | undefined): Loc {
  if (loc && typeof loc === "object") return loc;
  return { lang: loc || "en", numberLocale: loc || "en", grouping: true, hourCycle: undefined, timeZone: "UTC" };
}

function num(value: number, loc: Loc | string | undefined, options: Intl.NumberFormatOptions): string {
  const l = asLoc(loc);
  return value.toLocaleString(l.numberLocale, { ...options, useGrouping: l.grouping });
}

export function fmtPrice(value: number | null | undefined, loc: Loc | string = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return `€ ${num(value, loc, { minimumFractionDigits: 3, maximumFractionDigits: 3 })}`;
}

export function fmtPower(value: number | null | undefined, loc: Loc | string = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  if (Math.abs(value) >= 1000) {
    return `${num(value / 1000, loc, { maximumFractionDigits: 2 })} kW`;
  }
  return `${num(Math.round(value), loc, {})} W`;
}

export function fmtEuro(value: number | null | undefined, loc: Loc | string = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return `€ ${num(value, loc, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

/** Label, value and, when it is read from an entity, the role of that entity. */
export type LimitRow = [label: string, value: string, role?: string];

export interface LimitSource {
  limits?: { max_grid_import_w?: number | null; max_grid_export_w?: number | null } | Record<string, any>;
  readings?: Record<string, any>;
  discharge_floor?: Snapshot["discharge_floor"];
}

const isNumber = (v: unknown): v is number => typeof v === "number" && !Number.isNaN(v);

/**
 * Entity to open for a role. None when several sensors are added up (their total has no
 * entity of its own) or when Home Assistant does not know the entity.
 */
export function roleEntity(
  entities: { role: string; entity_id: string; state: string | null }[] | undefined,
  role: string,
): string | undefined {
  const rows = (entities ?? []).filter((e) => e.role === role);
  return rows.length === 1 && rows[0].state !== null ? rows[0].entity_id : undefined;
}

/**
 * Label/value/role rows for the active limits. The BMS limits are in ampere, with the power
 * behind them when the battery voltage is known; 0 A is a real limit and stays visible.
 * Victron uses a negative GX "maximum feed-in" (normally -1) for "no limit": no row then.
 */
export function limitRows(d: LimitSource, loc: Loc | string, tr: (key: string) => string): LimitRow[] {
  const rows: LimitRow[] = [];
  const imp = d.limits?.max_grid_import_w;
  const exp = d.limits?.max_grid_export_w;
  const feed = d.readings?.max_feed_in_w;
  if (imp) rows.push([tr("limit.import"), fmtPower(imp, loc)]);
  if (exp) rows.push([tr("limit.export"), fmtPower(exp, loc)]);
  const bms = (key: string, role: string, amps: unknown, watts: unknown) => {
    if (!isNumber(amps)) return;
    const power = isNumber(watts) && watts > 0 ? ` (${fmtPower(watts, loc)})` : "";
    rows.push([tr(key), `${fmtNumber(amps, 1, "A", loc)}${power}`, role]);
  };
  bms("limit.charge", "charge_current_limit", d.readings?.ccl_a, d.readings?.bms_charge_limit_w);
  bms("limit.discharge", "discharge_current_limit", d.readings?.dcl_a, d.readings?.bms_discharge_limit_w);
  const floor = d.discharge_floor?.limit_soc;
  if (isNumber(floor)) rows.push([tr("limit.soc_floor"), fmtNumber(floor, 0, "%", loc), "active_soc_limit"]);
  if (isNumber(feed) && feed >= 0) rows.push([tr("limit.feed_in"), fmtPower(feed, loc), "max_feed_in"]);
  return rows;
}

/**
 * Explains that Victron itself blocks discharging or charges; null when it does not.
 * While Smart ESS is `charging` as well, only the blocked discharging is worth a note.
 */
export function floorText(
  floor: Snapshot["discharge_floor"],
  loc: Loc | string,
  tr: (key: string) => string,
  charging = false,
): string | null {
  if (!floor?.blocked) return null;
  const parts = [tr(`floor.${charging ? "blocked" : floor.status}`)];
  if (isNumber(floor.limit_soc) && isNumber(floor.resume_soc)) {
    parts.push(
      tr("floor.limit")
        .replace("{limit}", fmtNumber(floor.limit_soc, 0, "%", loc))
        .replace("{resume}", fmtNumber(floor.resume_soc, 0, "%", loc)),
    );
  }
  if (floor.battery_life) parts.push(tr("floor.battery_life"));
  return parts.join(" ");
}

export function fmtNumber(value: number | null | undefined, digits = 1, unit = "", loc: Loc | string = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  const text = num(value, loc, { maximumFractionDigits: digits, minimumFractionDigits: 0 });
  return unit ? `${text} ${unit}` : text;
}

function timeOptions(l: Loc): Intl.DateTimeFormatOptions {
  return { hour: "2-digit", minute: "2-digit", timeZone: l.timeZone, ...(l.hourCycle ? { hourCycle: l.hourCycle } : {}) };
}

export function fmtTime(iso: string | null | undefined, loc: Loc): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleTimeString(loc.lang, timeOptions(loc));
}

export function fmtDateTime(iso: string | null | undefined, loc: Loc): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleString(loc.lang, { weekday: "short", ...timeOptions(loc) });
}

/** Short hour label for chart axes ("15" in 24 h, "3 PM" in 12 h). */
export function fmtHour(iso: string, loc: Loc): string {
  return new Date(iso).toLocaleTimeString(loc.lang, {
    hour: loc.hourCycle === "h23" ? "2-digit" : "numeric",
    timeZone: loc.timeZone,
    ...(loc.hourCycle ? { hourCycle: loc.hourCycle } : {}),
  });
}

/** Local calendar date (YYYY-MM-DD) of an ISO timestamp in a time zone. */
export function localDate(iso: string, tz: string): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: tz,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date(iso));
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "";
  return `${get("year")}-${get("month")}-${get("day")}`;
}

/** UTC ISO key used by the backend for quarter overrides. */
export function slotKey(iso: string): string {
  return new Date(iso).toISOString().replace(".000Z", "+00:00");
}

export interface ChartScale {
  min: number;
  max: number;
}

/** Price axis range that always includes zero and the given extra lines. */
export function priceScale(slots: PlanSlot[], extra: number[] = []): ChartScale {
  const values = slots
    .flatMap((s) => [s.buy, s.sell])
    .filter((v): v is number => v !== null && v !== undefined)
    .concat(extra);
  if (!values.length) return { min: 0, max: 0.5 };
  let min = Math.min(0, ...values);
  let max = Math.max(0, ...values);
  const pad = (max - min) * 0.08 || 0.05;
  min = min < 0 ? min - pad : 0;
  max = max + pad;
  return { min, max };
}

export function yFor(value: number, scale: ChartScale, height: number): number {
  return height - ((value - scale.min) / (scale.max - scale.min)) * height;
}

export type Period = "day" | "week" | "month" | "year" | "total";

/** Aggregate the daily history records into periods (keys sorted ascending). */
export function aggregateHistory(
  days: Record<string, Record<string, number>>,
  period: Period,
): { key: string; values: Record<string, number> }[] {
  const buckets = new Map<string, Record<string, number>>();
  for (const [day, record] of Object.entries(days)) {
    const key = periodKey(day, period);
    const bucket = buckets.get(key) ?? {};
    for (const [field, value] of Object.entries(record)) {
      bucket[field] = (bucket[field] ?? 0) + (value ?? 0);
    }
    buckets.set(key, bucket);
  }
  return [...buckets.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([key, values]) => ({ key, values }));
}

export interface PeriodSavings {
  key: string;
  trading_eur: number;
  self_use_eur: number;
  wear_eur: number;
  net_eur: number;
  complete: boolean;
  /** Cost over the compared days, null when none; partial: some tracked days are missing. */
  cost: { with_eur: number; without_eur: number; complete: boolean; partial: boolean; first: string; days: number } | null;
  /** First day with savings data. */
  first: string;
}

/** Euros the battery lowered the electricity cost, from the amounts as they are shown. */
export function costLowerEur(cost: { with_eur: number; without_eur: number }): number {
  return (Math.round(cost.without_eur * 100) - Math.round(cost.with_eur * 100)) / 100;
}

/** Color class of an amount as it is shown: green when the battery was cheaper, red when the grid was. */
export function resultClass(eur: number): "pos" | "neg" | "" {
  const cents = Math.round(eur * 100);
  return cents > 0 ? "pos" : cents < 0 ? "neg" : "";
}

/**
 * Color class of the cost difference. Energy charged today and used tomorrow already counts
 * as cost today, so fewer than seven days say nothing about the battery and stay neutral.
 */
export function costClass(cost: NonNullable<PeriodSavings["cost"]>): "pos" | "neg" | "" {
  return cost.days < 7 ? "" : resultClass(costLowerEur(cost));
}

/** Battery savings per period; a period is complete only when every day is. ``today`` is the running day. */
export function aggregateSavings(
  days: Record<string, Omit<DaySavings, "discharged_kwh"> | null>,
  period: Period,
  today = "",
): Map<string, PeriodSavings> {
  const out = new Map<string, PeriodSavings>();
  const counts = new Map<string, number>();
  const compared = new Map<string, number>();
  for (const [day, s] of Object.entries(days)) {
    if (!s) continue;
    const key = periodKey(day, period);
    const b = out.get(key) ?? { key, trading_eur: 0, self_use_eur: 0, wear_eur: 0, net_eur: 0, complete: true, cost: null, first: day };
    if (day < b.first) b.first = day;
    b.trading_eur += s.trading_eur;
    b.self_use_eur += s.self_use_eur;
    b.wear_eur += s.wear_eur;
    b.net_eur += s.net_eur;
    b.complete = b.complete && s.complete;
    if (s.cost_with_eur != null && s.cost_without_eur != null) {
      b.cost ??= { with_eur: 0, without_eur: 0, complete: true, partial: false, first: day, days: 0 };
      b.cost.days += 1;
      if (day < b.cost.first) b.cost.first = day;
      b.cost.with_eur += s.cost_with_eur;
      b.cost.without_eur += s.cost_without_eur;
      b.cost.complete = b.cost.complete && !!s.cost_complete;
      compared.set(key, (compared.get(key) ?? 0) + 1);
    }
    out.set(key, b);
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  // A period is complete only when every calendar day in it has savings data.
  for (const [key, b] of out) {
    if (period === "total") {
      // Shown with its start date, so only gaps after that date count as missing.
      b.complete = withoutGaps(days, b.first, today, (s) => s.complete);
      if (b.cost) b.cost.complete = withoutGaps(days, b.cost.first, today, (s) => s.cost_with_eur != null && !!s.cost_complete);
      continue;
    }
    const length = daysInPeriod(key, period);
    b.complete = b.complete && (counts.get(key) ?? 0) >= length;
    if (b.cost) {
      b.cost.complete = b.cost.complete && (compared.get(key) ?? 0) >= length;
      b.cost.partial = (compared.get(key) ?? 0) < (counts.get(key) ?? 0);
    }
  }
  return out;
}

/**
 * True when every day after ``first`` is ok, up to yesterday. The first day and the running
 * day are never whole days. Without ``today`` the last recorded day is checked as well.
 */
function withoutGaps<T>(days: Record<string, T | null>, first: string, today: string, ok: (s: T) => boolean): boolean {
  const noon = (day: string): number => Date.parse(`${day}T12:00:00Z`);
  const last = Object.keys(days).filter((d) => days[d]).sort().pop() ?? first;
  const end = today ? noon(today) : noon(last) + 86400000;
  for (let t = noon(first) + 86400000; t < end; t += 86400000) {
    const s = days[new Date(t).toISOString().slice(0, 10)];
    if (!s || !ok(s)) return false;
  }
  return true;
}

/** Number of calendar days in a period key (day, ISO week, month or year). */
export function daysInPeriod(key: string, period: Period): number {
  if (period === "day") return 1;
  if (period === "week") return 7;
  const year = Number(key.slice(0, 4));
  if (period === "month") return new Date(Date.UTC(year, Number(key.slice(5, 7)), 0)).getUTCDate();
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0 ? 366 : 365;
}

export function periodKey(day: string, period: Period): string {
  if (period === "total") return "total";
  if (period === "day") return day;
  if (period === "month") return day.slice(0, 7);
  if (period === "year") return day.slice(0, 4);
  // ISO week
  const date = new Date(`${day}T12:00:00Z`);
  const dayNum = (date.getUTCDay() + 6) % 7;
  date.setUTCDate(date.getUTCDate() - dayNum + 3);
  const firstThursday = new Date(Date.UTC(date.getUTCFullYear(), 0, 4));
  const week = 1 + Math.round(((date.getTime() - firstThursday.getTime()) / 86400000 - 3 + ((firstThursday.getUTCDay() + 6) % 7)) / 7);
  return `${date.getUTCFullYear()}-W${String(week).padStart(2, "0")}`;
}

/** Visual category of a slot for the chart legend. */
export function slotCategory(slot: PlanSlot): "charge" | "sell" | "blocked" | "rejected" | "idle" {
  if (slot.action === "charge") return "charge";
  if (slot.action === "sell") return "sell";
  if (slot.rejected.some((r) => r === "manual_block" || r === "blocked_window")) return "blocked";
  if (slot.candidate && slot.rejected.length) return "rejected";
  return "idle";
}

/** Plain number with the profile's number format (e.g. axis ticks). */
export function fmtFixed(value: number, digits: number, loc: Loc | string = "en"): string {
  return num(value, loc, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

/** Duration of a number of quarters: "3 h", "1 h 15 min", "45 min" (NL: "u"). */
export function fmtQuarters(quarters: number, loc: Loc | string = "en"): string {
  const minutes = Math.max(0, Math.round(quarters * 15));
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  const hu = asLoc(loc).lang.startsWith("nl") ? "u" : "h";
  if (!h) return `${m} min`;
  return m ? `${h} ${hu} ${m} min` : `${h} ${hu}`;
}

/** Readable label for a history bucket key (day, ISO week, month or year). */
export function fmtPeriodKey(key: string, period: Period, loc: Loc | string = "en"): string {
  const l = asLoc(loc);
  if (period === "day") {
    return new Date(`${key}T12:00:00Z`).toLocaleDateString(l.lang, { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
  }
  if (period === "week") {
    const [year, week] = key.split("-W");
    return `wk ${Number(week)} · ${year}`;
  }
  if (period === "month") {
    return new Date(`${key}-15T12:00:00Z`).toLocaleDateString(l.lang, { month: "short", year: "numeric", timeZone: "UTC" });
  }
  return key;
}

/** Long date (e.g. "1 januari 2027") for an ISO date string, or the input when invalid. */
export function fmtLongDate(iso: string, loc: Loc | string = "en"): string {
  const d = new Date(`${iso}T12:00:00Z`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(asLoc(loc).lang, { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
}

/** Hour interval for chart labels so that labels are at least `minPx` apart. */
export function labelHours(pxPerQuarter: number, minPx = 38): number {
  for (const hours of [1, 2, 3, 6, 12]) if (pxPerQuarter * 4 * hours >= minPx) return hours;
  return 24;
}

/**
 * Chart slots for recorded quarters, with empty placeholders for quarters that were not
 * recorded (Home Assistant down, no prices), so bars and the SoC line share one time axis.
 */
export function reviewSlots(
  records: { start: string; end: string; buy: number | null; sell: number | null; planned_action: PlanSlot["action"]; planned_power_w: number | null }[],
): PlanSlot[] {
  const out: PlanSlot[] = [];
  const slot = (start: string, end: string, extra: Partial<PlanSlot> = {}): PlanSlot => ({
    start, end, buy: null, sell: null, action: "none", candidate: null, reasons: [], rejected: [],
    margin: null, power_w: 0, override: null, past: true, ...extra,
  });
  let next: number | null = null;
  for (const r of records) {
    const start = Date.parse(r.start);
    while (next !== null && next < start) {
      out.push(slot(new Date(next).toISOString(), new Date(next + 900000).toISOString()));
      next += 900000;
    }
    out.push(slot(r.start, r.end, { buy: r.buy, sell: r.sell, action: r.planned_action, power_w: r.planned_power_w ?? 0 }));
    next = Date.parse(r.end);
  }
  return out;
}
