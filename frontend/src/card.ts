/**
 * Victron Smart ESS dashboard card.
 *
 * Renders the backend snapshot only. All trading decisions and the plan come from the
 * integration's central engine via the `victron_smart_ess/subscribe` WebSocket command.
 */

import { LitElement, css, html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { renderChart } from "./chart";
import "./editor";
import { ROLE_NAMES } from "./role-names";
import {
  aggregateHistory, aggregateSavings, costClass, costLowerEur, periodKey, resultClass, reviewSlots, type PeriodSavings,
  fmtDateTime,
  fmtEuro,
  fmtLongDate,
  fmtFixed,
  fmtPeriodKey,
  fmtQuarters,
  floorText,
  limitRows,
  roleEntity,
  type LimitRow,
  fmtNumber,
  fmtPower,
  fmtPrice,
  fmtTime,
  localDate,
  slotKey,
  makeLoc,
  type Loc,
  type Period,
} from "./format";
import { code, langOf, t } from "./localize";
import { NOTIFY_EVENTS, OPTION_HELP, OPTION_LABELS, SETTINGS, changePayload, getSetting, type SettingField } from "./settings-schema";
import type { DaySummary, CardConfig, HomeAssistant, PlanSlot, ReviewDay, ReviewRecord, ReviewReport, Snapshot } from "./types";
import { VERSION } from "./version";

type Tab = "overview" | "planning" | "settings" | "history" | "diagnostics";
const HISTORY_ROWS = 14;
const TABS: Tab[] = ["overview", "planning", "settings", "history", "diagnostics"];
const DOMAIN = "victron_smart_ess";
const BATTERY_LIFE_DOCS =
  "https://github.com/NickBootOne/victron-smart-ess/blob/main/docs/victron-control.md#minimum-soc-and-batterylife";

export class VictronSmartEssCard extends LitElement {
  static override properties = {
    hass: { attribute: false },
    _config: { state: true },
    _data: { state: true },
    _tab: { state: true },
    _day: { state: true },
    _selected: { state: true },
    _review: { state: true },
    _error: { state: true },
    _message: { state: true },
    _period: { state: true },
    _periodKey: { state: true },
    _periodRows: { state: true },
    _width: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: CardConfig;
  private _data?: Snapshot;
  private _tab: Tab = "overview";
  private _day: "yesterday" | "today" | "tomorrow" | "both" = "today";
  private _review: ReviewReport | null = null;
  private _reviewFor = "";
  private _selected: string | null = null;
  private _error: string | null = null;
  private _message: string | null = null;
  private _period: Period = "day";
  /** Selected row in the history table; the latest period when null. */
  private _periodKey: string | null = null;
  private _periodRows = HISTORY_ROWS;
  private _width = 0;
  private _resize?: ResizeObserver;
  private _unsub?: Promise<() => void>;
  private _subscribedEntry?: string;

  static getConfigElement(): HTMLElement {
    return document.createElement("victron-smart-ess-card-editor");
  }

  static getStubConfig(): CardConfig {
    return { type: "custom:victron-smart-ess-card", view: "full" };
  }

  setConfig(config: CardConfig): void {
    if (!config) throw new Error("Invalid configuration");
    this._config = { view: "full", ...config };
    if (this._config.view && this._config.view !== "full") this._tab = this._config.view as Tab;
    this._resubscribe();
  }

  getCardSize(): number {
    return this._config?.view === "overview" ? 5 : 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  private get uiLang(): "en" | "nl" {
    return langOf(this.hass?.locale?.language ?? this.hass?.language);
  }

  /** Formatting context from the user's HA profile (language, number/time format, time zone). */
  private get loc(): Loc {
    return makeLoc(this.hass?.locale, this.uiLang, this._data?.time_zone ?? "UTC");
  }

  private tr(key: string): string {
    return t(this.uiLang, key);
  }

  override connectedCallback(): void {
    super.connectedCallback();
    this._resubscribe();
    if (typeof ResizeObserver !== "undefined") {
      this._resize ??= new ResizeObserver((entries) => {
        const w = Math.round(entries[0]?.contentRect.width ?? 0);
        if (Math.abs(w - this._width) >= 4) this._width = w;
      });
      this._resize.observe(this);
    }
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unsubscribe();
    this._resize?.disconnect();
  }

  /** Text for a price basis code (e.g. "netting", "provider_return"). */
  private _basis(value: string | null | undefined): string {
    if (!value) return "–";
    const key = `basis.${value}`;
    const text = this.tr(key);
    if (text !== key) return text;
    return OPTION_LABELS[value]?.[this.uiLang] ?? value;
  }

  /** Netting / sell-price explanation shown above the planning chart. */
  private _sellNote(d: Snapshot): string | null {
    const netting = !!getSetting(d.settings, "tariff.netting_enabled");
    const end = String(getSetting(d.settings, "tariff.netting_end") ?? "");
    const model = this._basis(String(getSetting(d.settings, "tariff.sell_model") ?? ""));
    const today = d.plan?.days?.[0]?.date ?? "";
    if (netting && end && (!today || today < end)) {
      return this.tr("note.netting").replaceAll("{date}", fmtLongDate(end, this.loc)).replace("{model}", model);
    }
    return this.tr("note.sell_model").replace("{model}", this._basis(d.prices?.sell_basis ?? null));
  }

  protected override updated(changed: PropertyValues): void {
    if (changed.has("hass") && this.hass && !this._unsub) this._resubscribe();
    this._loadReview();
  }

  /** Planned versus actual is fetched on demand, again when a new quarter has started. */
  private _loadReview(): void {
    const d = this._data;
    if (!d?.now || !this.hass || this._tab !== "planning") return;
    const quarter = `${d.entry_id}|${slotKey(new Date(Math.floor(Date.parse(d.now) / 900000) * 900000).toISOString())}`;
    if (this._reviewFor === quarter) return;
    this._reviewFor = quarter;
    this.hass
      .callWS<ReviewReport>({ type: `${DOMAIN}/review`, entry_id: d.entry_id })
      .then((report) => (this._review = report))
      .catch(() => (this._reviewFor = ""));
  }

  private _reviewRecord(key: string): ReviewRecord | undefined {
    const r = this._review;
    return r ? [...r.yesterday.records, ...r.today.records].find((x) => slotKey(x.start) === key) : undefined;
  }

  private _unsubscribe(): void {
    if (this._unsub) {
      this._unsub.then((fn) => fn()).catch(() => undefined);
      this._unsub = undefined;
    }
  }

  private _resubscribe(): void {
    if (!this.hass || !this._config || !this.isConnected) return;
    if (this._unsub && this._subscribedEntry === (this._config.entry_id ?? "")) return;
    this._unsubscribe();
    this._subscribedEntry = this._config.entry_id ?? "";
    this._unsub = this.hass.connection.subscribeMessage<Snapshot>(
      (msg) => {
        this._data = msg;
        this._error = null;
      },
      { type: `${DOMAIN}/subscribe`, entry_id: this._config.entry_id || null },
    );
    this._unsub.catch((err) => {
      this._error = err?.message ?? this.tr("not_loaded");
      this._unsub = undefined;
    });
  }

  private async _ws(type: string, payload: Record<string, unknown> = {}): Promise<boolean> {
    if (!this.hass || !this._data) return false;
    try {
      await this.hass.callWS({ type: `${DOMAIN}/${type}`, entry_id: this._data.entry_id, ...payload });
      this._message = this.tr("saved");
      setTimeout(() => (this._message = null), 2500);
      return true;
    } catch (err: any) {
      const text = String(err?.message ?? err)
        .split(",")
        .map((part) => code(this.uiLang, part.trim()))
        .join(", ");
      this._message = `⚠ ${text}`;
      return false;
    }
  }

  // ----------------------------------------------------------------- render
  protected override render(): TemplateResult {
    const view = this._config?.view ?? "full";
    const d = this._data;
    const title = this._config?.title ?? d?.title ?? "Victron Smart ESS";
    if (this._error && !d) return html`<ha-card><div class="pad muted">${this._error}</div></ha-card>`;
    if (!d) return html`<ha-card><div class="pad muted">${this.tr("loading")}</div></ha-card>`;
    return html`
      <ha-card>
        <div class="header">
          <div class="title">${title}</div>
          ${d.settings.simulation ? html`<span class="badge sim">${this.tr("simulation")}</span>` : nothing}
        </div>
        ${view === "full"
          ? html`<div class="tabs" role="tablist">
              ${TABS.map(
                (tab) => html`<button role="tab" aria-selected=${this._tab === tab} class=${this._tab === tab ? "active" : ""} @click=${() => (this._tab = tab)}>
                  ${this.tr(`tab.${tab}`)}
                </button>`,
              )}
            </div>`
          : nothing}
        <div class="body">${this._renderTab(d)}</div>
        ${this._message ? html`<div class="toast">${this._message}</div>` : nothing}
      </ha-card>
    `;
  }

  private _renderTab(d: Snapshot): TemplateResult {
    switch (this._tab) {
      case "planning":
        return this._renderPlanning(d);
      case "settings":
        return this._renderSettings(d);
      case "history":
        return this._renderHistory(d);
      case "diagnostics":
        return this._renderDiagnostics(d);
      default:
        return this._renderOverview(d);
    }
  }

  // --------------------------------------------------------------- overview
  /** Open Home Assistant's own dialog (with the history graph) for an entity. */
  private _moreInfo(entityId: string): void {
    this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
  }

  /** Content that opens the more-info dialog; plain content when there is no entity. */
  private _link(content: unknown, entityId: string | undefined, cls: string): TemplateResult {
    if (!entityId) return html`<div class=${cls}>${content}</div>`;
    return html`<button type="button" class="more ${cls}" title=${this.tr("label.more_info")}
      @click=${() => this._moreInfo(entityId)}>${content}</button>`;
  }

  private _metric(label: string, value: string | TemplateResult, cls = "", entityId?: string): TemplateResult {
    return this._link(html`<span class="label">${label}</span><span class="value">${value}</span>`, entityId, `metric ${cls}`);
  }

  /** State with unit as Home Assistant shows it, or the reported state. */
  private _stateText(e: Snapshot["entities"][number]): string {
    const live = e.available ? this.hass?.states?.[e.entity_id] : undefined;
    const text = live && this.hass?.formatEntityState?.(live);
    return text || `${e.state ?? "–"}${e.available && e.unit ? ` ${e.unit}` : ""}`;
  }

  /** State of a mapped entity as Home Assistant shows it (translated), or null. */
  private _entityText(d: Snapshot, role: string): string | null {
    const row = d.entities?.find((e) => e.role === role && e.available);
    if (!row?.state) return null;
    const live = this.hass?.states?.[row.entity_id];
    return (live && this.hass?.formatEntityState?.(live)) || row.state;
  }

  private _renderOverview(d: Snapshot): TemplateResult {
    const r = d.readings ?? {};
    const dec = d.decision;
    const lang = this.uiLang;
    const soc = r.soc as number | null;
    const s = d.settings;
    const commOk = !(d.safety?.issues ?? []).some((i) =>
      ["setpoint_entity_unavailable", "write_failures", "readback_mismatch", "setpoint_not_restored", "soc_stale"].includes(i.code),
    );
    const own = d.sensors ?? {};
    const role = (key: string) => roleEntity(d.entities, key);
    const socCells = d.entities.filter((e) => e.role === "battery_soc_individual");
    const limits: LimitRow[] = limitRows(d, this.loc, (k) => this.tr(k));
    const essMode = this._entityText(d, "ess_mode");
    if (essMode) limits.unshift([this.tr("label.ess_mode"), essMode, "ess_mode"]);
    const margin = d.plan?.days?.[0]?.expected_margin_eur;
    const fullCharge = this._fullChargeNote(d);
    const admin = !!this.hass?.user?.is_admin;
    const safetyStatus = d.safety?.status ?? "ok";
    const dash = html`<span class="muted">–</span>`;
    return html`
      <div class="status ${dec?.action ?? "idle"}">
        <div class="status-main">
          <span class="dot"></span>
          <span class="status-action">${this.tr(`action.${dec?.action ?? "none"}`)}</span>
          <span class="muted">· ${this.tr(`mode.${s.control_mode}`)}</span>
        </div>
        <div class="status-reason">${dec ? code(lang, dec.reason) : "–"}</div>
        <div class="status-sub muted">
          ${this.tr("label.controller")}: ${this.tr(`controller.${dec?.controller ?? "victron_ess"}`)} ·
          ${this._link(html`${this.tr("label.setpoint")}: ${fmtPower(dec?.setpoint_w ?? null, this.loc)}`, own.target_grid_setpoint, "inline")}
          ${dec?.blocked?.length ? html` · ${dec.hold ? "" : "⚠ "}${dec.blocked.map((b) => code(lang, b)).join(", ")}` : nothing}
        </div>
      </div>

      <div class="soc">
        <div class="soc-head">
          ${this._link(html`${this.tr("label.soc")} <b class="soc-pct">${fmtNumber(soc, 0, "%", this.loc)}</b>`, role("battery_soc"), "inline")}
          ${this._link(html`${fmtNumber(r.available_kwh, 1, "", this.loc)} ${this.tr("label.of")} ${fmtNumber(r.capacity_kwh, 1, "kWh", this.loc)}`, own.available_energy, "inline muted")}
        </div>
        ${this._etaLine(d)}
        <div class="bar"><div class="fill" style="width:${soc ?? 0}%"></div>
          <div class="mark" style="left:${s.min_sell_soc}%" title="min sell"></div>
          <div class="mark" style="left:${s.restart_charge_soc}%" title="restart"></div>
          <div class="mark max" style="left:${s.max_charge_soc}%" title="max"></div>
        </div>
        ${(r.soc_individual ?? []).length
          ? html`<div class="individual">${this.tr("label.individual")}:
              ${(r.soc_individual as (number | null)[]).map((v, i) => this._link(html`#${i + 1} ${fmtNumber(v, 0, "%", this.loc)}`, socCells[i]?.entity_id, "chip"))}</div>`
          : nothing}
        ${this._floorNote(d)}
      </div>

      <section>
        <h3>${this.tr("section.now")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.battery_power"), fmtPower(r.battery_power_w, this.loc), "", role("battery_power"))}
          ${this._metric(this.tr("label.grid_power"), fmtPower(r.grid_power_w, this.loc), "", role("grid_power"))}
          ${this._metric(this.tr("label.pv_power"), fmtPower(r.pv_power_w, this.loc), "", role("pv_power"))}
          ${r.ev_power_w !== null && r.ev_power_w !== undefined ? this._metric(this.tr("label.ev_power"), fmtPower(r.ev_power_w, this.loc), "", role("ev_charger_power")) : nothing}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.prices")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.buy"), fmtPrice(d.prices?.current_buy, this.loc), "", own.current_buy_price)}
          ${this._metric(this.tr("label.sell"), fmtPrice(d.prices?.current_sell, this.loc), "", own.current_sell_price)}
          ${this._metric(this.tr("label.next_charge"), d.next_charge ? fmtDateTime(d.next_charge.start, this.loc) : dash, "charge", own.next_charge)}
          ${this._metric(this.tr("label.next_sell"), d.next_sell ? fmtDateTime(d.next_sell.start, this.loc) : dash, "sell", own.next_sell)}
        </div>
        ${this._link(
          html`<span class="muted">${this.tr("label.margin")}</span><b>${fmtEuro(margin, this.loc)}</b>`,
          own.expected_margin,
          "row-line",
        )}
      </section>

      <section>
        <h3>${this.tr("section.system")}</h3>
        <div class="chips">
          <span class="state ${safetyStatus === "ok" ? "good" : safetyStatus === "warning" ? "warn" : "bad"}">
            ${this.tr("label.safety")}: ${this.tr(`status.${safetyStatus}`)}</span>
          <span class="state ${commOk ? "good" : "bad"}">
            ${this.tr("label.communication")}: ${commOk ? this.tr("comm.ok") : this.tr("comm.problem")}</span>
        </div>
        <div class="limits">
          ${limits.length
            ? limits.map(([label, value, key]) =>
                this._link(html`<span class="muted">${label}</span><span>${value}</span>`, key && role(key), "row-line"),
              )
            : html`<div class="muted small">${this.tr("limit.none")}</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.control")}</h3>
        <div class="modebar" role="radiogroup">
          ${["auto", "normal_ess", "force_charge", "force_sell", "off"].map(
            (m) => html`<button role="radio" aria-checked=${s.control_mode === m} class=${s.control_mode === m ? "active" : ""}
              @click=${() => this._ws("set_mode", { mode: m })}>${this.tr(`mode.${m}`)}</button>`,
          )}
        </div>
        <div class="switches">
          ${["market_trading", "auto_charge", "auto_sell", "charge_until_full", "simulation"].map(
            (key) => html`<label class="switch-row">
              <span>${this.tr(`control.${key}`)}</span>
              <input type="checkbox" class="switch" role="switch" .checked=${!!s[key]} ?disabled=${!admin || (key === "charge_until_full" && !s[key] && !d.full_charge?.available)}
                @change=${(e: Event) => this._ws("update_settings", { changes: { [key]: (e.target as HTMLInputElement).checked } })} />
            </label>`,
          )}
        </div>
        ${fullCharge ? html`<div class="muted small">${fullCharge}</div>` : nothing}
      </section>
    `;
  }

  /** Why the battery is idle or charging without Smart ESS: Victron's own minimum SoC. */
  private _floorNote(d: Snapshot): TemplateResult | typeof nothing {
    const charging = d.decision?.action === "charge" && !d.settings.simulation;
    const text = floorText(d.discharge_floor, this.loc, (k) => this.tr(k), charging);
    if (!text) return nothing;
    return html`<div class="floor small">⚠ ${text}
      ${d.discharge_floor?.battery_life ? html`<a href=${BATTERY_LIFE_DOCS} target="_blank" rel="noreferrer">${this.tr("floor.docs")}</a>` : nothing}</div>`;
  }

  /** Explains the "charge until full" switch; the status comes from the engine. */
  private _fullChargeNote(d: Snapshot): string | null {
    const full = d.full_charge;
    if (!full) return null;
    if (!full.available) return this.tr("full.setup");
    const taper = this._taperText(full.taper_min ?? [], full.taper_quarters);
    if (full.status !== "off") return [this.tr(`full.${full.status}`), full.status === "active" ? taper : ""].join(" ").trim();
    return full.last_full ? [this.tr("full.last").replace("{time}", fmtDateTime(full.last_full, this.loc)), taper].join(" ").trim() : null;
  }

  /** How long the last phase took and how long is planned for it. */
  private _taperText(measured: number[], quarters: number | undefined): string {
    if (!quarters) return "";
    const planned = this.tr("full.taper").replace("{planned}", String(quarters * 15));
    const last = measured.length ? measured[measured.length - 1] : undefined;
    return last === undefined
      ? `${planned} ${this.tr("full.taper_estimate")}`
      : `${planned} ${this.tr("full.taper_measured").replace("{last}", fmtNumber(last, 0, "", this.loc)).replace("{count}", String(measured.length))}`;
  }

  // --------------------------------------------------------------- planning
  private _visibleSlots(d: Snapshot): PlanSlot[] {
    const slots = d.plan?.slots ?? [];
    if (this._day === "both" || !slots.length) return slots;
    const today = d.plan?.days?.[0]?.date;
    return slots.filter((s) => (localDate(s.start, d.time_zone) === today) === (this._day === "today"));
  }

  /** Why a day has no charging planned; the reason and the figures come from the engine. */
  private _noChargeNote(day: DaySummary | null | undefined): string | null {
    if (!day?.no_charge_reason) return null;
    return this.tr(`nocharge.${day.no_charge_reason}`)
      .replace("{value}", fmtPrice(day.no_charge_value, this.loc))
      .replace("{limit}", fmtPrice(day.no_charge_limit, this.loc));
  }

  /** Solar-aware charge target of a day; the target and the reason come from the engine. */
  /** "Expected full at about 14:30" / "empty at about 22:15", from the backend forecast. */
  private _etaLine(d: Snapshot): TemplateResult | typeof nothing {
    const eta = d.plan?.soc_eta;
    if (!eta || d.readings?.soc == null) return nothing;
    const time = fmtTime(eta.at, this.loc);
    // Same time zone as the clock time shown (the HA profile may use the browser zone).
    const tz = this.loc.timeZone;
    const day = localDate(eta.at, tz);
    const today = d.now ? localDate(d.now, tz) : day;
    const tomorrow = new Date(Date.parse(`${today}T12:00:00Z`) + 86400000).toISOString().slice(0, 10);
    // Today: the time; tomorrow: "tomorrow 02:15"; later (end of the plan): weekday and time.
    const when = day === today ? time : day === tomorrow ? this.tr("eta.tomorrow").replace("{time}", time) : fmtDateTime(eta.at, this.loc);
    return html`<div class="eta muted small ${eta.kind}">${this.tr(`eta.${eta.kind}`)
      .replace("{soc}", fmtNumber(eta.soc, 0, "%", this.loc))
      .replace("{time}", when)}</div>`;
  }

  /** Whether the SoC forecast of today and tomorrow follows the learned household use. */
  private _forecastLearned(d: Snapshot): boolean {
    const c = d.consumption;
    return !!(c && d.settings.consumption_planning && c.ready.weekday && c.ready.weekend);
  }

  /** While household use is still being learned, say how far it is. */
  private _consumptionNote(d: Snapshot): string | null {
    const c = d.consumption;
    if (!c || !d.settings.consumption_planning || (c.ready.weekday && c.ready.weekend)) return null;
    const part = (kind: "weekday" | "weekend") =>
      `${this.tr(`label.${kind}`)} ${c.ready[kind] ? "✓" : `${fmtNumber(c.days[kind], 0, "", this.loc)}/3`}`;
    return this.tr("consumption.learning").replace("{progress}", `${part("weekday")}, ${part("weekend")}`);
  }

  private _solarNote(day: DaySummary | null | undefined): string | null {
    if (!day?.charge_target_reason || day.charge_target_soc == null) return null;
    return this.tr(`solar.${day.charge_target_reason}`)
      .replace("{kwh}", fmtNumber(day.expected_solar_kwh, 1, "kWh", this.loc))
      .replace("{soc}", fmtNumber(day.charge_target_soc, 0, "%", this.loc));
  }

  private _renderPlanning(d: Snapshot): TemplateResult {
    const lang = this.uiLang;
    const plan = d.plan;
    if (this._day === "yesterday") return this._renderYesterday(d);
    if (!plan || !plan.slots.length) return html`${this._daySwitch()}<div class="muted pad">${this.tr("no_prices")}</div>`;
    const slots = this._visibleSlots(d);
    const dayIndex = this._day === "tomorrow" ? 1 : 0;
    const summary = this._day === "both" ? null : plan.days[dayIndex];
    const selected = plan.slots.find((s) => slotKey(s.start) === this._selected) ?? null;
    const sellNote = this._sellNote(d);
    const noCharge = this._noChargeNote(summary);
    const solarNote = this._solarNote(summary);
    const usage = this._consumptionNote(d);
    const todayUse = this._day === "today" && d.settings.consumption_planning ? d.consumption?.today_kwh : null;
    return html`
      ${this._daySwitch()}
      ${!plan.tomorrow_available ? html`<div class="note">${this.tr("tomorrow_unavailable")}</div>` : nothing}
      ${solarNote ? html`<div class="note info">${solarNote}</div>` : nothing}
      ${noCharge ? html`<div class="note">${noCharge}</div>` : nothing}
      ${sellNote ? html`<div class="note info">${sellNote}</div>` : nothing}
      ${usage ? html`<div class="note info">${usage}</div>` : nothing}
      ${slots.length
        ? html`<div class="chart-wrap">
            ${renderChart({
              slots,
              now: d.now,
              threshold: d.settings.absolute_charge_price ?? null,
              selected: this._selected,
              executed: d.executed ?? {},
              socForecast: plan.soc_forecast,
              loc: this.loc,
              width: Math.max((this._width || 400) - 32, 240),
              onSelect: (s) => (this._selected = slotKey(s.start)),
            })}
          </div>
          <div class="legend">
            ${["charge", "sell", "idle", "blocked", "rejected"].map((k) => html`<span><i class="sw ${k}"></i>${this.tr(`legend.${k}`)}</span>`)}
            <span><i class="ln sell"></i>${this.tr("legend.sell_price")}</span>
            <span><i class="ln thr"></i>${this.tr("label.threshold")}</span>
            ${plan.soc_forecast ? html`<span><i class="ln soc"></i>${this.tr(this._forecastLearned(d) ? "label.forecast_learned" : "label.forecast")}</span>` : nothing}
            <span><i class="sw exec"></i>${this.tr("label.executed")}</span>
          </div>`
        : html`<div class="muted pad">${this.tr("tomorrow_unavailable")}</div>`}
      ${selected ? this._renderSlotDetail(d, selected, slots) : nothing}
      ${summary
        ? html`<section>
            <h3>${this.tr("section.day_prices")}</h3>
            <div class="grid flow">
              ${this._metric(this.tr("label.avg_buy"), fmtPrice(summary.avg_buy, this.loc))}
              ${this._metric(this.tr("label.avg_sell"), fmtPrice(summary.avg_sell, this.loc))}
              ${this._metric(this.tr("label.min"), fmtPrice(summary.min_buy, this.loc))}
              ${this._metric(this.tr("label.max"), fmtPrice(summary.max_sell, this.loc))}
            </div>
          </section>
          <section>
            <h3>${this.tr("section.day_plan")}</h3>
            <div class="grid flow">
              ${this._metric(this.tr("label.charge_time"), fmtQuarters(summary.charge_quarters, this.loc), "charge")}
              ${this._metric(this.tr("label.sell_time"), fmtQuarters(summary.sell_quarters, this.loc), "sell")}
              ${this._metric(this.tr("label.margin_plan"), fmtEuro(summary.expected_margin_eur, this.loc))}
              ${todayUse != null ? this._metric(this.tr("label.expected_use"), fmtNumber(todayUse, 1, "kWh", this.loc)) : nothing}
              ${this._day === "today" && this._review?.today.summary.quarters ? this._asPlannedMetric(this._review.today) : nothing}
              ${summary.charge_target_soc != null
                ? html`${summary.expected_solar_kwh != null ? this._metric(this.tr("label.expected_solar"), fmtNumber(summary.expected_solar_kwh, 1, "kWh", this.loc)) : nothing}
                  ${this._metric(this.tr("label.charge_target"), fmtNumber(summary.charge_target_soc, 0, "%", this.loc))}`
                : nothing}
            </div>
          </section>`
        : nothing}
      ${plan.notes.filter((n) => n !== "tomorrow_prices_unavailable" && !(solarNote && n === "solar_forecast_unavailable")).map((n) => html`<div class="note">${code(lang, n)}</div>`)}
    `;
  }

  private _daySwitch(): TemplateResult {
    return html`<div class="segmented days">
      ${(["yesterday", "today", "tomorrow", "both"] as const).map(
        (k) => html`<button class=${this._day === k ? "active" : ""} @click=${() => {
          this._day = k;
          this._selected = null;
        }}>${this.tr(`label.${k}`)}</button>`,
      )}
    </div>`;
  }

  private _asPlannedMetric(day: ReviewDay): TemplateResult {
    const s = day.summary;
    return this._metric(this.tr("review.as_planned"), `${s.as_planned} / ${s.quarters}`);
  }

  /** What really happened in a past quarter, and why it differed from the plan. */
  private _actualLine(r: ReviewRecord | undefined): TemplateResult | typeof nothing {
    if (!r?.actual_action) return nothing;
    const lang = this.uiLang;
    const soc = r.soc_start != null && r.soc_end != null
      ? ` · ${this.tr("label.soc")} ${fmtNumber(r.soc_start, 0, "%", this.loc)} → ${fmtNumber(r.soc_end, 0, "%", this.loc)}`
      : "";
    const battery = r.battery_w != null ? ` · ${this.tr("label.battery_power")} ${fmtPower(r.battery_w, this.loc)}` : "";
    const same = r.actual_action === r.planned_action && !r.simulated;
    return html`<div class=${same ? "" : "warn"}>
      <span class="muted">${this.tr("review.actual")}:</span> ${this.tr(`action.${r.actual_action}`)}${battery}${soc}
      ${r.causes.length ? html`<br /><span class="muted">${this.tr("review.why")}:</span> ${r.causes.map((c) => code(lang, c)).join(", ")}` : nothing}
    </div>`;
  }

  /** Yesterday: what was planned, what was executed and the measured SoC. */
  private _renderYesterday(d: Snapshot): TemplateResult {
    const day = this._review?.yesterday;
    const lang = this.uiLang;
    if (!day?.records.length) return html`${this._daySwitch()}<div class="muted pad">${this.tr(this._review ? "review.empty" : "loading")}</div>`;
    const slots = reviewSlots(day.records);
    const executed = Object.fromEntries(day.records.filter((r) => r.actual_action).map((r) => [slotKey(r.start), r.actual_action as string]));
    const soc = day.records.filter((r) => r.soc_end != null).map((r) => [r.end, r.soc_end] as [string, number]);
    const selected = slots.find((s) => slotKey(s.start) === this._selected) ?? null;
    const s = day.summary;
    return html`
      ${this._daySwitch()}
      <div class="chart-wrap">
        ${renderChart({
          slots, now: undefined, threshold: d.settings.absolute_charge_price ?? null, selected: this._selected,
          executed, socForecast: soc.length ? soc : null, loc: this.loc,
          width: Math.max((this._width || 400) - 32, 240), onSelect: (x) => (this._selected = slotKey(x.start)),
        })}
      </div>
      <div class="legend">
        ${["charge", "sell", "idle"].map((k) => html`<span><i class="sw ${k}"></i>${this.tr(`legend.${k}`)}</span>`)}
        <span><i class="ln sell"></i>${this.tr("legend.sell_price")}</span>
        ${soc.length ? html`<span><i class="ln soc"></i>${this.tr("review.measured_soc")}</span>` : nothing}
        <span><i class="sw exec"></i>${this.tr("label.executed")}</span>
      </div>
      ${selected ? this._renderSlotDetail(d, selected, slots) : nothing}
      <section>
        <h3>${this.tr("review.title")}</h3>
        <div class="grid flow">${this._asPlannedMetric(day)}</div>
        ${s.causes.length
          ? html`<div class="rows">${s.causes.map(([c, n]) => html`<div class="row-line"><span class="muted">${code(lang, c)}</span><span>${fmtQuarters(n, this.loc)}</span></div>`)}</div>`
          : html`<div class="muted small">${this.tr("review.all_planned")}</div>`}
      </section>
    `;
  }

  private _renderSlotDetail(d: Snapshot, slot: PlanSlot, slots: PlanSlot[]): TemplateResult {
    const lang = this.uiLang;
    const key = slotKey(slot.start);
    const record = this._reviewRecord(key);
    // A finished quarter is shown with the plan it was reviewed against (frozen at its
    // start); the live plan no longer plans past quarters.
    const s: PlanSlot =
      record && slot.past ? { ...slot, action: record.planned_action, power_w: record.planned_power_w ?? 0 } : slot;
    const executed = d.executed?.[key];
    const index = slots.findIndex((x) => slotKey(x.start) === key);
    const stepTo = (delta: number): void => {
      const next = slots[index + delta];
      if (next) this._selected = slotKey(next.start);
    };
    return html`
      <div class="detail">
        <div class="detail-head">
          <button class="step" aria-label=${this.tr("label.prev_quarter")} ?disabled=${index <= 0} @click=${() => stepTo(-1)}>‹</button>
          <b>${fmtTime(s.start, this.loc)}–${fmtTime(s.end, this.loc)}</b>
          <button class="step" aria-label=${this.tr("label.next_quarter")} ?disabled=${index < 0 || index >= slots.length - 1} @click=${() => stepTo(1)}>›</button>
          <span class="pill ${s.action}">${this.tr(`label.planned`)}: ${this.tr(`action.${s.action}`)}</span>
          ${executed ? html`<span class="pill ${executed}">${this.tr("label.executed")}: ${this.tr(`action.${executed}`)}</span>` : nothing}
        </div>
        ${this._actualLine(record)}
        <div class="grid">
          ${this._metric(this.tr("label.buy"), fmtPrice(s.buy, this.loc))}
          ${this._metric(this.tr("label.sell"), fmtPrice(s.sell, this.loc))}
          ${this._metric(this.tr("label.power"), fmtPower(s.power_w, this.loc))}
          ${this._metric(this.tr("label.margin_kwh"), s.margin === null ? "–" : fmtPrice(s.margin, this.loc))}
          ${s.action === "charge" && s.charge_limit_soc != null ? this._metric(this.tr("label.stops_at"), fmtNumber(s.charge_limit_soc, 0, "%", this.loc)) : nothing}
        </div>
        ${s.reasons.length ? html`<div><span class="muted">${this.tr("label.why")}:</span> ${s.reasons.map((r) => code(lang, r)).join(", ")}</div>` : nothing}
        ${s.rejected.length ? html`<div class="warn"><span class="muted">${this.tr("label.blocked_by")}:</span> ${s.rejected.map((r) => code(lang, r)).join(", ")}</div>` : nothing}
        ${!s.past && this.hass?.user?.is_admin
          ? html`<div class="override-row"><span class="muted">${this.tr("label.override")}:</span>
              ${["auto", "charge", "sell", "idle", "block"].map(
                (a) => html`<button class=${(s.override ?? "auto") === a ? "active" : ""} @click=${() => this._ws("set_slot", { start: key, action: a })}>${this.tr(`override.${a}`)}</button>`,
              )}</div>`
          : nothing}
      </div>
    `;
  }

  // --------------------------------------------------------------- settings
  private _renderField(d: Snapshot, field: SettingField): TemplateResult {
    const lang = this.uiLang;
    const admin = !!this.hass?.user?.is_admin;
    let value = getSetting(d.settings, field.key);
    if (field.type === "percent" && typeof value === "number") value = Math.round(value * 1000) / 10;
    const onChange = (raw: any) => this._ws("update_settings", { changes: changePayload(field, raw) });
    const optionHelp = field.type === "select" ? OPTION_HELP[String(value)] : undefined;
    let input: TemplateResult;
    if (field.type === "boolean") {
      input = html`<input type="checkbox" class="switch" role="switch" .checked=${!!value} ?disabled=${!admin} @change=${(e: Event) => onChange((e.target as HTMLInputElement).checked)} />`;
    } else if (field.type === "select") {
      input = html`<select ?disabled=${!admin} @change=${(e: Event) => onChange((e.target as HTMLSelectElement).value)}>
        ${(field.options ?? []).map((o) => html`<option value=${o} ?selected=${o === value}>${OPTION_LABELS[o]?.[lang] ?? o}</option>`)}
      </select>`;
    } else if (field.type === "text") {
      input = html`<input type="text" .value=${value ?? ""} ?disabled=${!admin} @change=${(e: Event) => onChange((e.target as HTMLInputElement).value)} />`;
    } else {
      input = html`<span class="num"><input type="number" .value=${String(value ?? "")} min=${field.min ?? ""} max=${field.max ?? ""} step=${field.step ?? "any"} ?disabled=${!admin}
          @change=${(e: Event) => onChange((e.target as HTMLInputElement).value)} />${field.unit ? html`<span class="unit">${field.unit}</span>` : nothing}</span>`;
    }
    return html`<div class="field"><div class="flabel">${field.label[lang]}</div><div class="finput">${input}</div><div class="fhelp">${field.help[lang]}${optionHelp ? html`<div class="fhelp-option">${optionHelp[lang]}</div>` : nothing}</div></div>`;
  }

  private _renderSettings(d: Snapshot): TemplateResult {
    const lang = this.uiLang;
    const admin = !!this.hass?.user?.is_admin;
    const groups = ["strategy", "battery", "power", "prices", "advanced", "notifications"] as const;
    const tiers = (d.settings.charge_power_tiers ?? []) as { max_price: number; power_w: number }[];
    const windows = (d.settings.blocked_windows ?? []) as { start: string; end: string; action: string }[];
    return html`
      ${!admin ? html`<div class="note">${this.tr("admin_only")}</div>` : nothing}
      ${groups.map(
        (g) => html`<details class="group" ?open=${g === "strategy"}>
          <summary>${this.tr(`group.${g}`)}</summary>
          ${SETTINGS.filter((f) => f.group === g).map((f) => this._renderField(d, f))}
          ${g === "power" ? this._renderTiers(tiers, admin) : nothing}
          ${g === "strategy" ? this._renderWindows(windows, admin) : nothing}
          ${g === "notifications"
            ? NOTIFY_EVENTS.map(
                (ev) => html`<label class="switch-row"><span>${ev[lang]}</span><input type="checkbox" class="switch" role="switch" .checked=${!!d.settings.notify_events?.[ev.key]} ?disabled=${!admin}
                  @change=${(e: Event) => this._ws("update_settings", { changes: { notify_events: { ...d.settings.notify_events, [ev.key]: (e.target as HTMLInputElement).checked } } })} /></label>`,
              )
            : nothing}
        </details>`,
      )}
      ${admin
        ? html`<div class="actions">
            <button @click=${() => this._ws("reset_settings")}>${this.tr("reset")}</button>
            <button @click=${() => this._ws("clear_overrides")}>${this.tr("clear_overrides")}</button>
          </div>`
        : nothing}
    `;
  }

  private _renderTiers(tiers: { max_price: number; power_w: number }[], admin: boolean): TemplateResult {
    const lang = this.uiLang;
    const save = (next: typeof tiers) => this._ws("update_settings", { changes: { charge_power_tiers: next } });
    return html`<div class="field col">
      <div class="flabel">${lang === "nl" ? "Laadsetpoint bij lage/negatieve prijzen" : "Charge setpoint at low/negative prices"}</div>
      <div class="fhelp">${lang === "nl" ? "Bij een prijs op of onder de grens wordt dit setpoint gebruikt (begrensd door installatielimieten)." : "At or below the price, this setpoint is used (clamped to installation limits)."}</div>
      ${tiers.map(
        (tier, i) => html`<div class="tier">
          ≤ <input type="number" step="0.01" .value=${String(tier.max_price)} ?disabled=${!admin}
            @change=${(e: Event) => save(tiers.map((x, j) => (j === i ? { ...x, max_price: Number((e.target as HTMLInputElement).value) } : x)))} /> €/kWh →
          <input type="number" step="100" .value=${String(tier.power_w)} ?disabled=${!admin}
            @change=${(e: Event) => save(tiers.map((x, j) => (j === i ? { ...x, power_w: Math.round(Number((e.target as HTMLInputElement).value)) } : x)))} /> W
          ${admin ? html`<button class="icon" @click=${() => save(tiers.filter((_, j) => j !== i))}>✕</button>` : nothing}
        </div>`,
      )}
      ${admin ? html`<button class="small" @click=${() => save([...tiers, { max_price: -0.2, power_w: tiers[tiers.length - 1]?.power_w ?? 8000 }])}>+</button>` : nothing}
    </div>`;
  }

  private _renderWindows(windows: { start: string; end: string; action: string }[], admin: boolean): TemplateResult {
    const lang = this.uiLang;
    const save = (next: typeof windows) => this._ws("update_settings", { changes: { blocked_windows: next } });
    const edit = (i: number, key: string, value: string) => save(windows.map((w, j) => (j === i ? { ...w, [key]: value } : w)));
    return html`<div class="field col">
      <div class="flabel">${lang === "nl" ? "Geblokkeerde tijdvakken (dagelijks)" : "Blocked time windows (daily)"}</div>
      ${windows.map(
        (w, i) => html`<div class="tier">
          <input type="time" .value=${w.start} ?disabled=${!admin} @change=${(e: Event) => edit(i, "start", (e.target as HTMLInputElement).value)} /> –
          <input type="time" .value=${w.end} ?disabled=${!admin} @change=${(e: Event) => edit(i, "end", (e.target as HTMLInputElement).value)} />
          <select ?disabled=${!admin} @change=${(e: Event) => edit(i, "action", (e.target as HTMLSelectElement).value)}>
            ${["all", "charge", "sell"].map((a) => html`<option value=${a} ?selected=${w.action === a}>${a === "all" ? (lang === "nl" ? "alles" : "all") : this.tr(`legend.${a}`)}</option>`)}
          </select>
          ${admin ? html`<button class="icon" @click=${() => save(windows.filter((_, j) => j !== i))}>✕</button>` : nothing}
        </div>`,
      )}
      ${admin ? html`<button class="small" @click=${() => save([...windows, { start: "17:00", end: "20:00", action: "charge" }])}>+</button>` : nothing}
    </div>`;
  }

  // ---------------------------------------------------------------- history
  private _renderHistory(d: Snapshot): TemplateResult {
    const rows = aggregateHistory(d.history?.days ?? {}, this._period).reverse();
    const shown = rows.slice(0, this._periodRows);
    const capacity = d.limits.battery_capacity_kwh || 0;
    const cols: { key: string; label: string; unit: string; digits: number; kind: "measured" | "calc" }[] = [
      { key: "grid_import_kwh", label: "hist.import", unit: "kWh", digits: 1, kind: "measured" },
      { key: "grid_export_kwh", label: "hist.export", unit: "kWh", digits: 1, kind: "measured" },
      { key: "battery_charged_kwh", label: "hist.charged", unit: "kWh", digits: 1, kind: "measured" },
      { key: "battery_discharged_kwh", label: "hist.discharged", unit: "kWh", digits: 1, kind: "measured" },
      { key: "import_cost_eur", label: "hist.cost", unit: "€", digits: 2, kind: "calc" },
      { key: "export_revenue_eur", label: "hist.revenue", unit: "€", digits: 2, kind: "calc" },
    ];
    const selected = rows.find((r) => r.key === this._periodKey) ?? rows[0];
    const isTotal = this._period === "total";
    const start = isTotal ? Object.keys(d.history?.days ?? {}).sort()[0] : undefined;
    const title = (key: string) => (isTotal ? this.tr("period.total") : fmtPeriodKey(key, this._period, this.loc));
    const today = d.now ? localDate(d.now, d.time_zone) : "";
    const savings = aggregateSavings(d.history?.savings ?? {}, this._period, today);
    // The running period is never complete yet; that is not a gap in the data.
    const current = today ? periodKey(today, this._period) : "";
    const saved = (key: string) => {
      const s = savings.get(key);
      const mark = s && !s.complete && key !== current;
      return s ? html`<span class=${resultClass(s.net_eur)}>${fmtFixed(s.net_eur, 2, this.loc)}</span>${mark ? html`<span class="muted">*</span>` : nothing}` : html`<span class="muted">–</span>`;
    };
    const cost = (key: string, value: (c: NonNullable<PeriodSavings["cost"]>) => number, color = false) => {
      const c = savings.get(key)?.cost;
      const mark = c && (c.partial || (!c.complete && key !== current));
      return c ? html`<span class=${color ? costClass(c) : ""}>${fmtFixed(value(c), 2, this.loc)}</span>${mark ? html`<span class="muted">*</span>` : nothing}` : html`<span class="muted">–</span>`;
    };
    const cycles = (v: Record<string, number>) => (capacity ? fmtNumber((v.battery_discharged_kwh ?? 0) / capacity, 2, "", this.loc) : "–");
    return html`
      <div class="segmented days">
        ${(["day", "week", "month", "year", "total"] as Period[]).map(
          (p) => html`<button class=${this._period === p ? "active" : ""} @click=${() => this._setPeriod(p)}>${this.tr(`period.${p}`)}</button>`,
        )}
      </div>
      ${rows.length
        ? html`<section class="period-detail">
              <h3>${title(selected.key)}${start ? this._since(start) : nothing}</h3>
              <div class="grid flow">
                ${cols.map((c) =>
                  this._metric(
                    `${this.tr(c.label)}`,
                    c.unit === "€" ? fmtEuro(selected.values[c.key] ?? 0, this.loc) : fmtNumber(selected.values[c.key] ?? 0, c.digits, c.unit, this.loc),
                    c.kind,
                  ),
                )}
                ${this._metric(this.tr("hist.cycles"), cycles(selected.values), "calc")}
              </div>
            </section>
            ${this._savingsSection(savings.get(selected.key), title(selected.key), selected.key === current, isTotal)}
            ${isTotal ? nothing : html`<div class="muted small">${this.tr("hist.tap")}</div><div class="table-wrap"><table class="history">
              <thead>
                <tr><th class="sticky">${this.tr("hist.period")}</th>
                  <th class="calc">${this.tr("hist.without")}<span class="unit">€</span></th>
                  <th class="calc">${this.tr("hist.with")}<span class="unit">€</span></th>
                  <th class="calc">${this.tr("hist.lower")}<span class="unit">€</span></th>
                  <th class="calc">${this.tr("hist.saved")}<span class="unit">€</span></th>
                  ${cols.map((c) => html`<th class=${c.kind}>${this.tr(c.label)}<span class="unit">${c.unit}</span></th>`)}
                  <th class="calc">${this.tr("hist.cycles")}</th></tr>
              </thead>
              <tbody>
                ${shown.map(
                  (row) => html`<tr class=${row.key === selected.key ? "selected" : ""} @click=${() => this._selectPeriod(row.key)}>
                    <td class="sticky"><button class="link" aria-pressed=${row.key === selected.key ? "true" : "false"}>${title(row.key)}</button></td>
                    <td>${cost(row.key, (c) => c.without_eur)}</td>
                    <td>${cost(row.key, (c) => c.with_eur)}</td>
                    <td>${cost(row.key, costLowerEur, true)}</td>
                    <td>${saved(row.key)}</td>
                    ${cols.map((c) => html`<td>${fmtFixed(row.values[c.key] ?? 0, c.digits, this.loc)}</td>`)}
                    <td>${cycles(row.values)}</td></tr>`,
                )}
              </tbody></table></div>
            ${rows.length > shown.length ? html`<div class="actions"><button @click=${() => (this._periodRows += HISTORY_ROWS)}>${this.tr("hist.more")}</button></div>` : nothing}
            <div class="legend"><span><i class="sw measured"></i>${this.tr("history.measured")}</span><span><i class="sw calc"></i>${this.tr("history.calculated")}</span></div>`}`
        : html`<div class="muted pad">${this.tr("history.empty")}</div>`}
      <div class="note info">${this.tr("history.note")}</div>
    `;
  }

  private _since(day: string): TemplateResult {
    return html` <span class="muted small">${this.tr("hist.since").replace("{date}", fmtLongDate(day, this.loc))}</span>`;
  }

  private _setPeriod(period: Period): void {
    this._period = period;
    this._periodKey = null;
    this._periodRows = HISTORY_ROWS;
  }

  /** Show the details of a table row, which are above the table. */
  private async _selectPeriod(key: string): Promise<void> {
    this._periodKey = key;
    await this.updateComplete;
    this.renderRoot.querySelector(".period-detail")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  /** Calculated battery savings for the selected period, with how it is calculated. */
  private _savingsSection(s: PeriodSavings | undefined, period: string, running: boolean, total: boolean): TemplateResult {
    return html`<section>
      <h3>${this.tr("savings.title")} · ${period}${total && s ? this._since(s.first) : nothing}</h3>
      ${s
        ? html`<div class="grid flow">
            ${this._metric(this.tr("savings.net"), fmtEuro(s.net_eur, this.loc), `calc ${resultClass(s.net_eur)}`)}
            ${this._metric(this.tr("savings.trading"), fmtEuro(s.trading_eur, this.loc), "calc")}
            ${this._metric(this.tr("savings.self_use"), fmtEuro(s.self_use_eur, this.loc), "calc")}
            ${this._metric(this.tr("savings.wear"), fmtEuro(-s.wear_eur, this.loc), "calc")}
          </div>
          ${this._costComparison(s, running, total)}
          ${running && !(total && !s.complete) ? html`<div class="muted small">${this.tr("savings.so_far")}</div>` : s.complete ? nothing : html`<div class="muted small">* ${this.tr("savings.incomplete")}</div>`}`
        : html`<div class="muted small">${this.tr("savings.none")}</div>`}
      ${s ? html`<div class="muted small">${this.tr("savings.colors")}</div>` : nothing}
      <details class="explain"><summary class="muted small">${this.tr("savings.how")}</summary>
        <div class="muted small">${this.tr("savings.method")}</div>
        <div class="muted small">${this.tr("cost.method")}</div></details>
    </section>`;
  }

  /** Electricity cost of the period without and with the battery, and the difference. */
  private _costComparison(s: PeriodSavings, running: boolean, total: boolean): TemplateResult {
    if (!s.cost) return html`<div class="muted small">${this.tr("cost.none")}</div>`;
    // From the rounded amounts, so the difference matches the two rows above it.
    const lower = costLowerEur(s.cost);
    const amount = fmtEuro(Math.abs(lower), this.loc);
    const text = lower === 0 ? amount : this.tr(lower > 0 ? "cost.lower" : "cost.higher").replace("{amount}", amount);
    return html`<div class="rows compare">
        ${this._row(this.tr("cost.without"), fmtEuro(s.cost.without_eur, this.loc))}
        ${this._row(this.tr("cost.with"), fmtEuro(s.cost.with_eur, this.loc))}
        ${this._row(this.tr("cost.difference"), html`<b class=${costClass(s.cost)}>${text}</b>`)}
      </div>
      ${total ? html`<div class="muted small">${this.tr("cost.since").replace("{date}", fmtLongDate(s.cost.first, this.loc))}</div>` : nothing}
      ${s.cost.partial || ((total || !running) && !s.cost.complete) ? html`<div class="muted small">* ${this.tr("cost.incomplete")}</div>` : nothing}`;
  }

  // ------------------------------------------------------------ diagnostics
  private _row(label: string, value: string | TemplateResult, cls = ""): TemplateResult {
    return html`<div class="row-line ${cls}"><span class="muted">${label}</span><span class="rv">${value}</span></div>`;
  }

  private _renderDiagnostics(d: Snapshot): TemplateResult {
    const lang = this.uiLang;
    const a = d.actuator ?? {};
    const dec = d.decision;
    const copy = async () => {
      await navigator.clipboard?.writeText(JSON.stringify(d, null, 2));
      this._message = this.tr("diag.copied");
    };
    const issues = d.safety?.issues ?? [];
    const failures = Number(a.write_failures ?? 0);
    const mismatches = Number(a.readback_mismatches ?? 0);
    const lastError = a.last_error ?? d.last_error;
    const human = (role: string) => role.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
    return html`
      <section>
        <h3>${this.tr("diag.actuator")}</h3>
        <div class="rows">
          ${this._row(this.tr("diag.version"), d.version === VERSION ? d.version : `${d.version} · ${this.tr("diag.card")} ${VERSION}`)}
          ${this._row(this.tr("diag.method"), this.tr(`method.${d.control_method}`) === `method.${d.control_method}` ? d.control_method : this.tr(`method.${d.control_method}`))}
          ${this._row(this.tr("diag.desired"), fmtPower(a.desired_w, this.loc))}
          ${this._row(this.tr("diag.written"), fmtPower(a.written_w, this.loc))}
          ${this._row(this.tr("diag.readback"), fmtPower(a.readback_w, this.loc))}
          ${this._row(this.tr("diag.failures"), String(failures), failures ? "bad" : "")}
          ${this._row(this.tr("diag.mismatches"), String(mismatches), mismatches ? "bad" : "")}
          ${this._row(this.tr("diag.dess"), d.readings?.dess_state ?? "–")}
          ${this._row(this.tr("diag.last_error"), lastError ?? this.tr("diag.none"), lastError ? "bad" : "")}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.decision")}</h3>
        <div class="rows">
          ${dec
            ? html`${this._row(this.tr("diag.action"), this.tr(`action.${dec.action}`))}
              ${this._row(this.tr("label.reason"), code(lang, dec.reason))}
              ${this._row(this.tr("label.controller"), this.tr(`controller.${dec.controller}`))}
              ${this._row(this.tr("label.setpoint"), fmtPower(dec.setpoint_w ?? null, this.loc))}`
            : html`<div class="muted">–</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.issues")}</h3>
        ${issues.length
          ? html`<div class="rows">${issues.map(
              (i) => html`<div class="row-line issue ${i.severity}"><span>${code(lang, i.code)}${i.detail ? html` <span class="muted">(${i.detail})</span>` : nothing}</span>
                <span class="state ${i.severity === "warning" ? "warn" : "bad"}">${i.severity === "warning" ? this.tr("status.warning") : i.severity === "block_trading" ? this.tr("status.trading_blocked") : this.tr("status.blocked")}</span></div>`,
            )}</div>`
          : html`<div class="chips"><span class="state good">${this.tr("diag.none")}</span></div>`}
      </section>

      <section>
        <h3>${this.tr("diag.prices")}</h3>
        <div class="rows">
          ${this._row(this.tr("diag.provider"), d.provider ?? "–")}
          ${this._row(this.tr("diag.price_entity"), html`<span class="mono">${d.prices?.entity_id ?? "–"}</span>`, "stack")}
          ${this._row(this.tr("diag.quarters"), String(d.prices?.count ?? 0))}
          ${this._row(this.tr("diag.buy_basis"), this._basis(d.prices?.buy_basis))}
          ${this._row(this.tr("diag.sell_basis"), this._basis(d.prices?.sell_basis))}
          ${(d.prices?.errors ?? []).length ? this._row("⚠", (d.prices!.errors as string[]).map((e) => code(lang, e)).join(", "), "bad") : nothing}
        </div>
        ${[...new Set((d.prices?.warnings ?? []) as string[])].map((w) => html`<div class="note">${code(lang, w)}</div>`)}
      </section>

      <section>
        <h3>${this.tr("diag.entities")}</h3>
        <div class="rows">
          ${d.entities.map(
            (e) => this._link(
              html`<span class="ename"><span>${ROLE_NAMES[e.role]?.[lang] ?? human(e.role)}</span><span class="mono muted">${e.entity_id}</span></span>
              <span class="evalue"><span>${this._stateText(e)}</span><span class="muted small">${e.age_s === null ? "–" : `${e.age_s} s`}</span></span>`,
              e.state === null ? undefined : e.entity_id,
              `entity ${e.available ? "" : "bad"}`,
            ),
          )}
        </div>
      </section>
      <div class="actions"><button @click=${copy}>${this.tr("diag.copy")}</button></div>
      <div class="muted small">${this.tr("diag.download_hint")}</div>
    `;
  }

  static override styles = css`
    :host {
      display: block;
      --vse-charge: var(--success-color, #2e7d32);
      --vse-sell: var(--warning-color, #ef6c00);
      --vse-sell-line: var(--error-color, #c62828);
      --vse-idle: var(--disabled-color, #9e9e9e);
      --vse-blocked: #f9a825;
      --vse-rejected: color-mix(in srgb, var(--disabled-color, #9e9e9e) 55%, transparent);
      --vse-soc: var(--info-color, #1e88e5);
      --vse-radius: var(--ha-card-border-radius, 12px);
    }
    ha-card { overflow: hidden; }
    .pad { padding: 16px; }
    /* Resets the button look; stays above the layout classes so that those win. */
    .more { font: inherit; color: inherit; text-align: left; background: none; border: none; border-radius: 0; padding: 0; margin: 0; }
    .more.row-line, .more.entity { width: 100%; }
    .more:hover { opacity: 0.75; }
    .more:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
    .inline { display: inline; }
    .muted { color: var(--secondary-text-color); }
    .small { font-size: 0.8em; }
    .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 16px 4px; flex-wrap: wrap; }
    .title { font-size: 1.15em; font-weight: 500; }
    .badge { font-size: 0.75em; padding: 2px 8px; border-radius: 10px; }
    .badge.sim { background: color-mix(in srgb, var(--info-color, #1e88e5) 18%, transparent); color: var(--info-color, #1e88e5); }
    .tabs { display: flex; gap: 2px; padding: 0 8px; border-bottom: 1px solid var(--divider-color); overflow-x: auto; scrollbar-width: none; }
    .tabs::-webkit-scrollbar { display: none; }
    .tabs button { flex: 1 0 auto; background: none; border: none; padding: 10px 6px 8px; color: var(--secondary-text-color); cursor: pointer; border-bottom: 2px solid transparent; font: inherit; white-space: nowrap; }
    .tabs button.active { background: none; border-radius: 0; color: var(--primary-color); border-bottom-color: var(--primary-color); font-weight: 500; }
    .tabs button:not(.active):hover { color: var(--primary-text-color); }
    .body { padding: 12px 16px 16px; display: flex; flex-direction: column; gap: 12px; }
    .status { border-radius: var(--vse-radius); padding: 10px 12px; background: color-mix(in srgb, var(--vse-idle) 12%, transparent); }
    .status.charge { background: color-mix(in srgb, var(--vse-charge) 14%, transparent); }
    .status.sell { background: color-mix(in srgb, var(--vse-sell) 14%, transparent); }
    .status-main { display: flex; align-items: center; gap: 8px; font-size: 1.1em; }
    .status-action { font-weight: 600; }
    .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--vse-idle); }
    .status.charge .dot { background: var(--vse-charge); }
    .status.sell .dot { background: var(--vse-sell); }
    .status-reason { margin-top: 2px; }
    .status-sub { font-size: 0.85em; margin-top: 2px; }
    .floor { margin-top: 8px; padding: 6px 10px; border-left: 3px solid var(--warning-color, #ffa600); line-height: 1.4; }
    .floor a { color: var(--primary-color); }
    .eta { margin: -2px 0 6px; }
    .soc-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-bottom: 6px; flex-wrap: wrap; }
    .soc-pct { font-size: 1.15em; margin-left: 4px; }
    section { display: flex; flex-direction: column; gap: 6px; }
    section h3 { margin: 4px 0 0; font-size: 0.78em; font-weight: 500; text-transform: uppercase; letter-spacing: 0.06em; color: var(--secondary-text-color); }
    .grid.flow { grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); }
    .row-line { display: flex; justify-content: space-between; gap: 12px; padding: 4px 2px; font-size: 0.92em; }
    .limits .row-line + .row-line { border-top: 1px solid var(--divider-color); }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .state { font-size: 0.85em; padding: 3px 10px; border-radius: 12px; display: inline-flex; align-items: center; gap: 6px; }
    .state::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
    .state.good { color: var(--vse-charge); background: color-mix(in srgb, var(--vse-charge) 14%, transparent); }
    .state.warn { color: var(--vse-blocked); background: color-mix(in srgb, var(--vse-blocked) 16%, transparent); }
    .state.bad { color: var(--error-color, #c62828); background: color-mix(in srgb, var(--error-color, #c62828) 14%, transparent); }
    /* Buttons keep their text on one line and wrap to a next row on a narrow card. */
    .modebar { display: flex; flex-wrap: wrap; gap: 1px; background: var(--divider-color); border: 1px solid var(--divider-color); border-radius: 10px; overflow: hidden; }
    .modebar button { flex: 1 1 auto; border: none; border-radius: 0; padding: 8px 10px; background: var(--ha-card-background, var(--card-background-color)); font-size: 0.85em; line-height: 1.2; white-space: nowrap; }
    .modebar button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); }
    .switches { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 6px 12px; }
    /* A tile per switch: side by side, a switch would otherwise seem to belong to the next label. */
    .switches .switch-row { padding: 8px 10px; border-radius: 8px; background: var(--secondary-background-color, rgba(127, 127, 127, 0.1)); }
    .switch-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 6px 2px; cursor: pointer; }
    input.switch { appearance: none; -webkit-appearance: none; flex: none; width: 36px; height: 20px; margin: 0; border-radius: 10px; background: var(--disabled-color, #9e9e9e); position: relative; cursor: pointer; transition: background 0.2s; }
    input.switch::after { content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform 0.2s; }
    input.switch:checked { background: var(--primary-color); }
    input.switch:checked::after { transform: translateX(16px); }
    input.switch:disabled { opacity: 0.5; cursor: default; }
    .bar { position: relative; height: 12px; border-radius: 6px; background: var(--divider-color); overflow: hidden; }
    .fill { height: 100%; background: var(--vse-charge); transition: width 0.4s; }
    .mark { position: absolute; top: 0; width: 2px; height: 100%; background: var(--primary-text-color); opacity: 0.35; }
    .mark.max { opacity: 0.6; }
    .individual { margin-top: 6px; font-size: 0.85em; display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .chip { padding: 1px 6px; border-radius: 8px; background: var(--secondary-background-color); }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 6px 12px; }
    .metric { display: flex; flex-direction: column; padding: 6px 8px; border-radius: 8px; background: var(--secondary-background-color, rgba(127,127,127,0.08)); min-width: 0; }
    .metric .label { font-size: 0.75em; color: var(--secondary-text-color); }
    .metric .value { font-weight: 500; overflow: hidden; text-overflow: ellipsis; }
    .metric.charge .value { color: var(--vse-charge); }
    .metric.sell .value { color: var(--vse-sell); }
    .metric.safety-blocked .value, .metric.safety-trading_blocked .value { color: var(--error-color, #c62828); }
    .metric.safety-warning .value { color: var(--vse-blocked); }
    .controls { display: flex; flex-direction: column; gap: 8px; }
    .modes, .segmented, .override-row, .actions { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    button { font: inherit; font-size: 0.9em; cursor: pointer; border-radius: 16px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); padding: 4px 12px; }
    button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
    button.icon, button.small { padding: 2px 8px; }
    .segmented.days { flex-wrap: nowrap; }
    .segmented.days button { flex: 1 1 auto; padding: 4px 6px; white-space: nowrap; }
    .toggles { display: flex; flex-wrap: wrap; gap: 4px 16px; }
    .toggle { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
    .note { font-size: 0.85em; padding: 6px 10px; border-radius: 8px; background: color-mix(in srgb, var(--vse-blocked) 16%, transparent); }
    .note.info { background: var(--secondary-background-color); color: var(--secondary-text-color); }
    .chart-wrap { width: 100%; overflow: hidden; }
    .chart { display: block; max-width: 100%; touch-action: pan-y; user-select: none; }
    .detail-head .step { min-width: 40px; min-height: 36px; font-size: 20px; line-height: 1; padding: 0 8px; }
    .chart .grid { stroke: var(--divider-color); stroke-width: 0.5; }
    .chart .grid.zero { stroke: var(--secondary-text-color); stroke-width: 1; }
    .chart .tick { font-size: 9px; fill: var(--secondary-text-color); }
    .chart .threshold { stroke: var(--vse-charge); stroke-dasharray: 3 3; stroke-width: 1; }
    .chart .now { stroke: var(--primary-text-color); stroke-width: 1.2; }
    .chart .slot { cursor: pointer; }
    .chart .slot .hit { fill: transparent; }
    .chart .slot:hover .hit, .chart .slot.selected .hit { fill: color-mix(in srgb, var(--primary-color) 15%, transparent); }
    .chart .slot.past { opacity: 0.45; }
    .chart .override { fill: var(--primary-color); }
    .legend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 0.78em; color: var(--secondary-text-color); }
    .legend span { display: inline-flex; align-items: center; gap: 4px; }
    .sw { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
    .sw.charge { background: var(--vse-charge); } .sw.sell { background: var(--vse-sell); } .sw.idle { background: var(--vse-idle); }
    .sw.blocked { background: var(--vse-blocked); } .sw.rejected { background: var(--vse-rejected); }
    .sw.exec { height: 4px; background: var(--primary-text-color); }
    .sw.measured { background: var(--vse-charge); } .sw.calc { background: var(--vse-soc); }
    .ln { width: 14px; height: 0; border-top: 2px solid; display: inline-block; }
    .ln.sell { border-color: var(--vse-sell-line); } .ln.thr { border-color: var(--vse-charge); border-top-style: dashed; } .ln.soc { border-color: var(--vse-soc); border-top-style: dashed; }
    .detail { border: 1px solid var(--divider-color); border-radius: var(--vse-radius); padding: 10px; display: flex; flex-direction: column; gap: 8px; }
    .detail-head { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .pill { font-size: 0.8em; padding: 1px 8px; border-radius: 10px; background: var(--secondary-background-color); }
    .pill.charge { background: color-mix(in srgb, var(--vse-charge) 20%, transparent); }
    .pill.sell { background: color-mix(in srgb, var(--vse-sell) 20%, transparent); }
    .warn { color: var(--vse-sell); }
    details.group { border: 1px solid var(--divider-color); border-radius: var(--vse-radius); padding: 0 12px; }
    details.group[open] { padding-bottom: 6px; }
    details.group summary { cursor: pointer; font-weight: 500; padding: 10px 0; list-style: none; display: flex; justify-content: space-between; align-items: center; }
    details.group summary::-webkit-details-marker { display: none; }
    details.group summary::after { content: "›"; font-size: 1.3em; line-height: 1; color: var(--secondary-text-color); transition: transform 0.2s; }
    details.group[open] summary::after { transform: rotate(90deg); }
    .field { display: grid; grid-template-columns: minmax(min-content, 1fr) minmax(0, auto); column-gap: 12px; row-gap: 2px; align-items: center; padding: 8px 0; border-top: 1px solid var(--divider-color); }
    .field .fhelp { grid-column: 1 / -1; }
    .finput { justify-self: end; min-width: 0; max-width: 100%; }
    .finput select { max-width: min(260px, 100%); text-overflow: ellipsis; }
    .finput input[type="text"] { max-width: 100%; box-sizing: border-box; }
    .field.col { display: flex; flex-direction: column; align-items: stretch; gap: 6px; }
    .flabel { font-size: 0.95em; }
    .fhelp-option { margin-top: 4px; color: var(--primary-text-color); }
    .fhelp { font-size: 0.78em; color: var(--secondary-text-color); }
    .num { display: flex; align-items: center; gap: 4px; white-space: nowrap; }
    .num input[type="number"] { flex: 0 1 90px; min-width: 0; }
    .unit { font-size: 0.8em; color: var(--secondary-text-color); }
    input[type="number"], input[type="text"], input[type="time"], select { font: inherit; padding: 4px 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
    input[type="number"] { width: 90px; }
    .tier { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .table-wrap { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; font-size: 0.85em; }
    th, td { text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--divider-color); }
    table.history th, table.history td { text-align: right; white-space: nowrap; }
    table.history th { font-weight: 500; vertical-align: bottom; white-space: normal; }
    table.history th .unit { display: block; font-weight: 400; }
    table.history .sticky { text-align: left; position: sticky; left: 0; background: var(--ha-card-background, var(--card-background-color)); }
    .pos, .metric.pos .value { color: var(--vse-charge); }
    .neg, .metric.neg .value { color: var(--error-color, #c62828); }
    table.history tbody tr { cursor: pointer; }
    table.history tr.selected td { background: color-mix(in srgb, var(--primary-color) 15%, var(--ha-card-background, var(--card-background-color))); }
    table.history button.link { border: 0; border-radius: 0; background: none; padding: 0; font-size: 1em; white-space: nowrap; text-decoration: underline dotted; }
    .period-detail { scroll-margin-top: 72px; }
    .rows { display: flex; flex-direction: column; }
    .rows > * + * { border-top: 1px solid var(--divider-color); }
    .rv { text-align: right; min-width: 0; overflow-wrap: anywhere; }
    .row-line.stack { flex-direction: column; gap: 2px; }
    .row-line.stack .rv { text-align: left; font-size: 0.85em; }
    .row-line.bad .rv { color: var(--error-color, #c62828); }
    .entity { display: flex; justify-content: space-between; gap: 12px; padding: 6px 2px; font-size: 0.92em; }
    .ename, .evalue { display: flex; flex-direction: column; min-width: 0; }
    .ename .mono { font-size: 0.75em; overflow-wrap: anywhere; }
    .evalue { text-align: right; flex: 0 0 auto; max-width: 50%; overflow-wrap: anywhere; }
    .entity.bad .evalue span:first-child, .entity.bad .ename span:first-child { color: var(--error-color, #c62828); }
    th.measured { border-top: 3px solid var(--vse-charge); } th.calc { border-top: 3px solid var(--vse-soc); }
    tr.bad td { color: var(--error-color, #c62828); }
    .mono { font-family: var(--code-font-family, monospace); font-size: 0.85em; word-break: break-all; }
    h4 { margin: 4px 0 0; font-weight: 500; }
    ul { margin: 0; padding-left: 18px; }
    li.block_all { color: var(--error-color, #c62828); } li.block_trading { color: var(--vse-sell); }
    .toast { position: sticky; bottom: 0; padding: 6px 16px; background: var(--secondary-background-color); font-size: 0.85em; }
    @media (max-width: 480px) { .body { padding: 10px; } .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  `;
}

if (!customElements.get("victron-smart-ess-card")) {
  customElements.define("victron-smart-ess-card", VictronSmartEssCard);
}

(window as any).customCards = (window as any).customCards || [];
if (!(window as any).customCards.some((c: any) => c.type === "victron-smart-ess-card")) {
  (window as any).customCards.push({
    type: "victron-smart-ess-card",
    name: "Victron Smart ESS",
    description: "Price-aware Victron ESS control: overview, planning, settings, history and diagnostics.",
    preview: false,
    documentationURL: "https://github.com/NickBootOne/victron-smart-ess/blob/main/docs/dashboard.md",
  });
}

console.info(`%c VICTRON-SMART-ESS-CARD %c ${VERSION} `, "background:#2e7d32;color:#fff", "");
