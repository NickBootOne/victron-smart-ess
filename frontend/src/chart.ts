/** Price / plan chart rendered as SVG (no external chart library). */

import { svg, type TemplateResult } from "lit";
import { fmtFixed, fmtHour, labelHours, priceScale, slotCategory, slotKey, yFor, type ChartScale, type Loc } from "./format";
import type { PlanSlot } from "./types";

export interface ChartOptions {
  slots: PlanSlot[];
  now: string | undefined;
  threshold: number | null;
  selected: string | null;
  executed: Record<string, string>;
  socForecast: [string, number][] | null;
  /** Display locale: time zone and 12/24 h labels follow the user's HA profile. */
  loc: Loc;
  /** Available width in CSS pixels; the chart is drawn 1:1 so text is never stretched. */
  width: number;
  onSelect: (slot: PlanSlot) => void;
}

const MIN_H = 170;
const MAX_H = 320;
const AXIS = 34;
const MIN_STEP = 2;
const EXEC_H = 5;

export const COLORS: Record<string, string> = {
  charge: "var(--vse-charge)",
  sell: "var(--vse-sell)",
  idle: "var(--vse-idle)",
  blocked: "var(--vse-blocked)",
  rejected: "var(--vse-rejected)",
};

/** Plot height for the available width: taller charts when there is room (panel view). */
export function chartHeight(width: number): number {
  return Math.min(MAX_H, Math.max(MIN_H, Math.round(width * 0.42)));
}

/** Index of the slot under an x position in SVG coordinates (clamped to the slots). */
export function slotIndexAt(x: number, width: number, n: number): number {
  const step = (width - AXIS - 4) / Math.max(n, 1);
  return Math.min(n - 1, Math.max(0, Math.floor((x - AXIS) / step)));
}

function ticks(scale: ChartScale): number[] {
  const span = scale.max - scale.min;
  const step = span > 0.8 ? 0.2 : span > 0.4 ? 0.1 : span > 0.2 ? 0.05 : 0.02;
  const out: number[] = [];
  for (let v = Math.ceil(scale.min / step) * step; v <= scale.max + 1e-9; v += step) out.push(Math.round(v * 1000) / 1000);
  return out;
}

export function renderChart(opts: ChartOptions): TemplateResult {
  const { slots } = opts;
  const n = Math.max(slots.length, 1);
  const step = Math.max(MIN_STEP, (Math.max(opts.width, 200) - AXIS - 4) / n);
  const GAP = step >= 4 ? 1 : 0.5;
  const BAR = Math.max(step - GAP, 1);
  const width = AXIS + n * step + 4;
  const H = chartHeight(width);
  const scale = priceScale(slots, opts.threshold !== null ? [opts.threshold] : []);
  const y = (v: number) => yFor(v, scale, H);
  const zero = y(0);
  const nowMs = opts.now ? Date.parse(opts.now) : Date.now();
  const x = (i: number) => AXIS + i * step;

  const sellPoints = slots
    .map((s, i) => (s.sell === null ? null : `${x(i) + BAR / 2},${y(s.sell)}`))
    .filter(Boolean)
    .join(" ");

  let nowX: number | null = null;
  slots.forEach((s, i) => {
    const start = Date.parse(s.start);
    const end = Date.parse(s.end);
    if (nowMs >= start && nowMs < end) nowX = x(i) + ((nowMs - start) / (end - start)) * BAR;
  });

  // hour labels, spaced to fit, in the Home Assistant time zone
  const every = labelHours(step);
  const fmt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: opts.loc.timeZone });
  const labels = slots
    .map((s, i) => ({ i, hm: fmt.format(new Date(s.start)), label: fmtHour(s.start, opts.loc) }))
    .filter(({ hm }) => hm.endsWith(":00") && Number(hm.slice(0, 2)) % every === 0);

  let socLine: TemplateResult | null = null;
  if (opts.socForecast && opts.socForecast.length > 1 && slots.length) {
    const first = Date.parse(slots[0].start);
    const last = Date.parse(slots[slots.length - 1].end);
    const span = last - first;
    const pts = opts.socForecast
      .map(([ts, v]) => {
        const t = Date.parse(ts);
        if (t < first || t > last) return null;
        const px = AXIS + ((t - first) / span) * (n * step);
        return `${px},${H - (v / 100) * H}`;
      })
      .filter(Boolean)
      .join(" ");
    socLine = svg`<polyline points=${pts} fill="none" stroke="var(--vse-soc)" stroke-width="1.5" stroke-dasharray="4 3" />`;
  }

  // Tap or drag across the chart to pick a quarter: the whole width is the target, so a
  // quarter is easy to hit on a phone even when its bar is only a few pixels wide.
  const pick = (e: PointerEvent): void => {
    const el = e.currentTarget as SVGSVGElement;
    const rect = el.getBoundingClientRect();
    if (!rect.width) return;
    const i = slotIndexAt(((e.clientX - rect.left) * width) / rect.width, width, n);
    if (slots[i] && slots[i].buy !== null && opts.selected !== slotKey(slots[i].start)) opts.onSelect(slots[i]);
  };
  const down = (e: PointerEvent): void => {
    (e.currentTarget as SVGSVGElement).setPointerCapture?.(e.pointerId);
    pick(e);
  };
  const move = (e: PointerEvent): void => {
    if (e.buttons) pick(e);
  };

  return svg`
    <svg viewBox="0 0 ${width} ${H + 26}" width=${width} height=${H + 26} class="chart" role="img"
      @pointerdown=${down} @pointermove=${move}>
      ${ticks(scale).map(
        (v) => svg`
          <line x1=${AXIS} x2=${width} y1=${y(v)} y2=${y(v)} class="grid ${v === 0 ? "zero" : ""}" />
          <text x=${AXIS - 4} y=${y(v) + 3} class="tick" text-anchor="end">${fmtFixed(v, 2, opts.loc)}</text>`,
      )}
      ${slots.map((s, i) => {
        if (s.buy === null) return null;
        const cat = slotCategory(s);
        const top = Math.min(y(s.buy), zero);
        const h = Math.max(Math.abs(y(s.buy) - zero), 1);
        const key = slotKey(s.start);
        const executed = opts.executed[key];
        return svg`
          <g class="slot ${s.past ? "past" : ""} ${opts.selected === key ? "selected" : ""}">
            <rect x=${x(i) - GAP / 2} y="0" width=${BAR + GAP} height=${H + EXEC_H + 4} class="hit" />
            <rect x=${x(i)} y=${top} width=${BAR} height=${h} fill=${COLORS[cat]} rx="1" />
            ${s.override ? svg`<circle cx=${x(i) + BAR / 2} cy=${top - 4} r="2" class="override" />` : null}
            ${executed && executed !== "idle" && executed !== "none"
              ? svg`<rect x=${x(i)} y=${H + 3} width=${BAR} height=${EXEC_H} fill=${COLORS[executed] ?? COLORS.idle} />`
              : null}
          </g>`;
      })}
      <polyline points=${sellPoints} fill="none" stroke="var(--vse-sell-line)" stroke-width="1.5" />
      ${opts.threshold !== null
        ? svg`<line x1=${AXIS} x2=${width} y1=${y(opts.threshold)} y2=${y(opts.threshold)} class="threshold" />`
        : null}
      ${socLine}
      ${nowX !== null ? svg`<line x1=${nowX} x2=${nowX} y1="0" y2=${H + EXEC_H + 4} class="now" />` : null}
      ${labels.map(
        ({ i, label }) => svg`<text x=${x(i)} y=${H + 22} class="tick" text-anchor=${i === 0 ? "start" : "middle"}>${label}</text>`,
      )}
    </svg>`;
}
