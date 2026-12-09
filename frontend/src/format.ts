/** Pure formatting and aggregation helpers (unit tested). */

import type { PlanSlot } from "./types";

export function fmtPrice(value: number | null | undefined, lang = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return `€ ${value.toLocaleString(lang, { minimumFractionDigits: 3, maximumFractionDigits: 3 })}`;
}

export function fmtPower(value: number | null | undefined, lang = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  if (Math.abs(value) >= 1000) {
    return `${(value / 1000).toLocaleString(lang, { maximumFractionDigits: 2 })} kW`;
  }
  return `${Math.round(value).toLocaleString(lang)} W`;
}

export function fmtNumber(value: number | null | undefined, digits = 1, unit = "", lang = "en"): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  const text = value.toLocaleString(lang, { maximumFractionDigits: digits, minimumFractionDigits: 0 });
  return unit ? `${text} ${unit}` : text;
}

export function fmtTime(iso: string | null | undefined, tz: string, lang = "en"): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", timeZone: tz });
}

export function fmtDateTime(iso: string | null | undefined, tz: string, lang = "en"): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleString(lang, {
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: tz,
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

export type Period = "day" | "week" | "month" | "year";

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

export function periodKey(day: string, period: Period): string {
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
