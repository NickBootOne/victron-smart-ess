/**
 * Victron Smart ESS dashboard card.
 *
 * Renders the backend snapshot only. All trading decisions and the plan come from the
 * integration's central engine via the `victron_smart_ess/subscribe` WebSocket command.
 */

import { LitElement, css, html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { renderChart } from "./chart";
import "./editor";
import {
  aggregateHistory,
  fmtDateTime,
  fmtEuro,
  limitRows,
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
import { NOTIFY_EVENTS, OPTION_LABELS, SETTINGS, changePayload, getSetting, type SettingField } from "./settings-schema";
import type { CardConfig, HomeAssistant, PlanSlot, Snapshot } from "./types";
import { VERSION } from "./version";

type Tab = "overview" | "planning" | "settings" | "history" | "diagnostics";
const TABS: Tab[] = ["overview", "planning", "settings", "history", "diagnostics"];
const DOMAIN = "victron_smart_ess";

export class VictronSmartEssCard extends LitElement {
  static override properties = {
    hass: { attribute: false },
    _config: { state: true },
    _data: { state: true },
    _tab: { state: true },
    _day: { state: true },
    _selected: { state: true },
    _error: { state: true },
    _message: { state: true },
    _period: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: CardConfig;
  private _data?: Snapshot;
  private _tab: Tab = "overview";
  private _day: "today" | "tomorrow" | "both" = "today";
  private _selected: string | null = null;
  private _error: string | null = null;
  private _message: string | null = null;
  private _period: Period = "day";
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
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unsubscribe();
  }

  protected override updated(changed: PropertyValues): void {
    if (changed.has("hass") && this.hass && !this._unsub) this._resubscribe();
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
  private _metric(label: string, value: string | TemplateResult, cls = ""): TemplateResult {
    return html`<div class="metric ${cls}"><span class="label">${label}</span><span class="value">${value}</span></div>`;
  }

  private _renderOverview(d: Snapshot): TemplateResult {
    const r = d.readings ?? {};
    const dec = d.decision;
    const lang = this.uiLang;
    const soc = r.soc as number | null;
    const s = d.settings;
    const commOk = !(d.safety?.issues ?? []).some((i) =>
      ["setpoint_entity_unavailable", "write_failures", "readback_mismatch", "soc_stale"].includes(i.code),
    );
    const limits = limitRows(d, this.loc, (k) => this.tr(k));
    const margin = d.plan?.days?.[0]?.expected_margin_eur;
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
          ${this.tr("label.setpoint")}: ${fmtPower(dec?.setpoint_w ?? null, this.loc)}
          ${dec?.blocked?.length ? html` · ⚠ ${dec.blocked.map((b) => code(lang, b)).join(", ")}` : nothing}
        </div>
      </div>

      <div class="soc">
        <div class="soc-head">
          <span>${this.tr("label.soc")} <b class="soc-pct">${fmtNumber(soc, 0, "%", this.loc)}</b></span>
          <span class="muted">${fmtNumber(r.available_kwh, 1, "", this.loc)} ${this.tr("label.of")} ${fmtNumber(r.capacity_kwh, 1, "kWh", this.loc)}</span>
        </div>
        <div class="bar"><div class="fill" style="width:${soc ?? 0}%"></div>
          <div class="mark" style="left:${s.min_sell_soc}%" title="min sell"></div>
          <div class="mark" style="left:${s.restart_charge_soc}%" title="restart"></div>
          <div class="mark max" style="left:${s.max_charge_soc}%" title="max"></div>
        </div>
        ${(r.soc_individual ?? []).length
          ? html`<div class="individual">${this.tr("label.individual")}:
              ${(r.soc_individual as (number | null)[]).map((v, i) => html`<span class="chip">#${i + 1} ${fmtNumber(v, 0, "%", this.loc)}</span>`)}</div>`
          : nothing}
      </div>

      <section>
        <h3>${this.tr("section.now")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.battery_power"), fmtPower(r.battery_power_w, this.loc))}
          ${this._metric(this.tr("label.grid_power"), fmtPower(r.grid_power_w, this.loc))}
          ${this._metric(this.tr("label.pv_power"), fmtPower(r.pv_power_w, this.loc))}
          ${r.ev_power_w !== null && r.ev_power_w !== undefined ? this._metric(this.tr("label.ev_power"), fmtPower(r.ev_power_w, this.loc)) : nothing}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.prices")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.buy"), fmtPrice(d.prices?.current_buy, this.loc))}
          ${this._metric(this.tr("label.sell"), fmtPrice(d.prices?.current_sell, this.loc))}
          ${this._metric(this.tr("label.next_charge"), d.next_charge ? fmtDateTime(d.next_charge.start, this.loc) : dash, "charge")}
          ${this._metric(this.tr("label.next_sell"), d.next_sell ? fmtDateTime(d.next_sell.start, this.loc) : dash, "sell")}
        </div>
        <div class="row-line">
          <span class="muted">${this.tr("label.margin")}</span>
          <b>${fmtEuro(margin, this.loc)}</b>
        </div>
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
            ? limits.map(([label, value]) => html`<div class="row-line"><span class="muted">${label}</span><span>${value}</span></div>`)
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
          ${["market_trading", "auto_charge", "auto_sell", "simulation"].map(
            (key) => html`<label class="switch-row">
              <span>${this.tr(`control.${key}`)}</span>
              <input type="checkbox" class="switch" role="switch" .checked=${!!s[key]} ?disabled=${!admin}
                @change=${(e: Event) => this._ws("update_settings", { changes: { [key]: (e.target as HTMLInputElement).checked } })} />
            </label>`,
          )}
        </div>
      </section>
    `;
  }

  // --------------------------------------------------------------- planning
  private _visibleSlots(d: Snapshot): PlanSlot[] {
    const slots = d.plan?.slots ?? [];
    if (this._day === "both" || !slots.length) return slots;
    const today = d.plan?.days?.[0]?.date;
    return slots.filter((s) => (localDate(s.start, d.time_zone) === today) === (this._day === "today"));
  }

  private _renderPlanning(d: Snapshot): TemplateResult {
    const lang = this.uiLang;
    const plan = d.plan;
    if (!plan || !plan.slots.length) return html`<div class="muted pad">${this.tr("no_prices")}</div>`;
    const slots = this._visibleSlots(d);
    const dayIndex = this._day === "tomorrow" ? 1 : 0;
    const summary = this._day === "both" ? null : plan.days[dayIndex];
    const selected = plan.slots.find((s) => slotKey(s.start) === this._selected) ?? null;
    return html`
      <div class="segmented">
        ${(["today", "tomorrow", "both"] as const).map(
          (k) => html`<button class=${this._day === k ? "active" : ""} @click=${() => (this._day = k)}>${this.tr(`label.${k}`)}</button>`,
        )}
      </div>
      ${!plan.tomorrow_available ? html`<div class="note">${this.tr("tomorrow_unavailable")}</div>` : nothing}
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
              onSelect: (s) => (this._selected = slotKey(s.start)),
            })}
          </div>
          <div class="legend">
            ${["charge", "sell", "idle", "blocked", "rejected"].map((k) => html`<span><i class="sw ${k}"></i>${this.tr(`legend.${k}`)}</span>`)}
            <span><i class="ln sell"></i>${this.tr("legend.sell_price")}</span>
            <span><i class="ln thr"></i>${this.tr("label.threshold")}</span>
            ${plan.soc_forecast ? html`<span><i class="ln soc"></i>${this.tr("label.forecast")}</span>` : nothing}
            <span><i class="sw exec"></i>${this.tr("label.executed")}</span>
          </div>`
        : html`<div class="muted pad">${this.tr("tomorrow_unavailable")}</div>`}
      ${summary
        ? html`<div class="grid stats">
            ${this._metric(this.tr("label.avg_buy"), fmtPrice(summary.avg_buy, this.loc))}
            ${this._metric(this.tr("label.avg_sell"), fmtPrice(summary.avg_sell, this.loc))}
            ${this._metric(this.tr("label.min"), fmtPrice(summary.min_buy, this.loc))}
            ${this._metric(this.tr("label.max"), fmtPrice(summary.max_sell, this.loc))}
            ${this._metric(this.tr("label.charge_time"), `${(summary.charge_quarters * 15) / 60} h`, "charge")}
            ${this._metric(this.tr("label.sell_time"), `${(summary.sell_quarters * 15) / 60} h`, "sell")}
            ${this._metric(this.tr("label.margin"), summary.expected_margin_eur === null ? "–" : `€ ${summary.expected_margin_eur.toFixed(2)}`)}
          </div>`
        : nothing}
      ${selected ? this._renderSlotDetail(d, selected) : nothing}
      ${plan.notes.filter((n) => n !== "tomorrow_prices_unavailable").map((n) => html`<div class="note">${code(lang, n)}</div>`)}
    `;
  }

  private _renderSlotDetail(d: Snapshot, s: PlanSlot): TemplateResult {
    const lang = this.uiLang;
    const key = slotKey(s.start);
    const executed = d.executed?.[key];
    return html`
      <div class="detail">
        <div class="detail-head">
          <b>${fmtTime(s.start, this.loc)}–${fmtTime(s.end, this.loc)}</b>
          <span class="pill ${s.action}">${this.tr(`label.planned`)}: ${this.tr(`action.${s.action}`)}</span>
          ${executed ? html`<span class="pill ${executed}">${this.tr("label.executed")}: ${this.tr(`action.${executed}`)}</span>` : nothing}
        </div>
        <div class="grid">
          ${this._metric(this.tr("label.buy"), fmtPrice(s.buy, this.loc))}
          ${this._metric(this.tr("label.sell"), fmtPrice(s.sell, this.loc))}
          ${this._metric(this.tr("label.power"), fmtPower(s.power_w, this.loc))}
          ${this._metric(this.tr("label.margin"), s.margin === null ? "–" : `${fmtPrice(s.margin, this.loc)}/kWh`)}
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
    let input: TemplateResult;
    if (field.type === "boolean") {
      input = html`<input type="checkbox" .checked=${!!value} ?disabled=${!admin} @change=${(e: Event) => onChange((e.target as HTMLInputElement).checked)} />`;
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
    return html`<div class="field"><div><div class="flabel">${field.label[lang]}</div><div class="fhelp">${field.help[lang]}</div></div>${input}</div>`;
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
                (ev) => html`<label class="toggle"><input type="checkbox" .checked=${!!d.settings.notify_events?.[ev.key]} ?disabled=${!admin}
                  @change=${(e: Event) => this._ws("update_settings", { changes: { notify_events: { ...d.settings.notify_events, [ev.key]: (e.target as HTMLInputElement).checked } } })} />
                  <span>${ev[lang]}</span></label>`,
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
    const rows = aggregateHistory(d.history?.days ?? {}, this._period).slice(-14).reverse();
    const capacity = d.limits.battery_capacity_kwh || 0;
    const measured = ["grid_import_kwh", "grid_export_kwh", "battery_charged_kwh", "battery_discharged_kwh"];
    const calculated = ["import_cost_eur", "export_revenue_eur"];
    return html`
      <div class="segmented">
        ${(["day", "week", "month", "year"] as Period[]).map(
          (p) => html`<button class=${this._period === p ? "active" : ""} @click=${() => (this._period = p)}>${this.tr(`period.${p}`)}</button>`,
        )}
      </div>
      <div class="note">${this.tr("history.note")}</div>
      ${rows.length
        ? html`<div class="table-wrap"><table>
            <thead>
              <tr><th></th>${measured.map((f) => html`<th class="measured">${this.tr(`field.${f}`)}</th>`)}
              ${calculated.map((f) => html`<th class="calc">${this.tr(`field.${f}`)}</th>`)}
              <th class="calc">${this.tr("field.cycles")}</th></tr>
            </thead>
            <tbody>
              ${rows.map(
                (row) => html`<tr><td>${row.key}</td>
                  ${measured.map((f) => html`<td>${fmtNumber(row.values[f], 1, "", this.loc)}</td>`)}
                  ${calculated.map((f) => html`<td>${fmtNumber(row.values[f], 2, "", this.loc)}</td>`)}
                  <td>${capacity ? fmtNumber((row.values.battery_discharged_kwh ?? 0) / capacity, 2, "", this.loc) : "–"}</td></tr>`,
              )}
            </tbody></table></div>
          <div class="legend"><span><i class="sw measured"></i>${this.tr("history.measured")}</span><span><i class="sw calc"></i>${this.tr("history.calculated")}</span></div>`
        : html`<div class="muted pad">${this.tr("history.empty")}</div>`}
    `;
  }

  // ------------------------------------------------------------ diagnostics
  private _renderDiagnostics(d: Snapshot): TemplateResult {
    const lang = this.uiLang;
    const a = d.actuator ?? {};
    const copy = async () => {
      await navigator.clipboard?.writeText(JSON.stringify(d, null, 2));
      this._message = this.tr("diag.copied");
    };
    return html`
      <div class="grid">
        ${this._metric(this.tr("diag.version"), `${d.version} · card ${VERSION}`)}
        ${this._metric(this.tr("diag.method"), d.control_method)}
        ${this._metric(this.tr("diag.desired"), fmtPower(a.desired_w, this.loc))}
        ${this._metric(this.tr("diag.written"), fmtPower(a.written_w, this.loc))}
        ${this._metric(this.tr("diag.readback"), fmtPower(a.readback_w, this.loc))}
        ${this._metric(this.tr("diag.failures"), String(a.write_failures ?? 0))}
        ${this._metric(this.tr("diag.mismatches"), String(a.readback_mismatches ?? 0))}
        ${this._metric(this.tr("diag.dess"), d.readings?.dess_state ?? "–")}
        ${this._metric(this.tr("diag.last_error"), a.last_error ?? d.last_error ?? this.tr("diag.none"))}
      </div>
      <h4>${this.tr("diag.decision")}</h4>
      <div class="mono">${d.decision ? `${d.decision.action} · ${code(lang, d.decision.reason)} · ${d.decision.controller} · ${d.decision.setpoint_w ?? "–"} W` : "–"}</div>
      <h4>${this.tr("diag.issues")}</h4>
      ${(d.safety?.issues ?? []).length
        ? html`<ul>${d.safety!.issues.map((i) => html`<li class=${i.severity}>${code(lang, i.code)} ${i.detail ? html`<span class="muted">(${i.detail})</span>` : nothing} – ${i.severity}</li>`)}</ul>`
        : html`<div class="muted">${this.tr("diag.none")}</div>`}
      <h4>${this.tr("diag.prices")}</h4>
      <div class="mono">${d.provider} · ${d.prices?.entity_id} · ${d.prices?.count ?? 0} quarters · ${d.prices?.buy_basis ?? "–"} / ${d.prices?.sell_basis ?? "–"}
        ${(d.prices?.errors ?? []).length ? html`<br />⚠ ${(d.prices!.errors as string[]).join(", ")}` : nothing}</div>
      <h4>${this.tr("diag.entities")}</h4>
      <div class="table-wrap"><table>
        <tbody>
          ${d.entities.map(
            (e) => html`<tr class=${e.available ? "" : "bad"}><td>${e.role}</td><td class="mono">${e.entity_id}</td>
              <td>${e.state ?? "–"} ${e.unit ?? ""}</td><td>${e.age_s === null ? "–" : `${e.age_s}s`}</td></tr>`,
          )}
        </tbody></table></div>
      <div class="actions"><button @click=${copy}>${this.tr("diag.copy")}</button></div>
      <div class="muted small">${this.tr("diag.download_hint")}</div>
    `;
  }

  static override styles = css`
    :host {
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
    .muted { color: var(--secondary-text-color); }
    .small { font-size: 0.8em; }
    .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 16px 4px; flex-wrap: wrap; }
    .title { font-size: 1.15em; font-weight: 500; }
    .badge { font-size: 0.75em; padding: 2px 8px; border-radius: 10px; }
    .badge.sim { background: color-mix(in srgb, var(--info-color, #1e88e5) 18%, transparent); color: var(--info-color, #1e88e5); }
    .tabs { display: flex; gap: 2px; padding: 0 8px; border-bottom: 1px solid var(--divider-color); overflow-x: auto; }
    .tabs button { background: none; border: none; padding: 10px 10px 8px; color: var(--secondary-text-color); cursor: pointer; border-bottom: 2px solid transparent; font: inherit; white-space: nowrap; }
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
    .modebar { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); border: 1px solid var(--divider-color); border-radius: 10px; overflow: hidden; }
    .modebar button { border: none; border-radius: 0; padding: 8px 4px; background: none; font-size: 0.85em; line-height: 1.2; white-space: normal; }
    .modebar button + button { border-left: 1px solid var(--divider-color); }
    .modebar button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); }
    .switches { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0 16px; }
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
    .toggles { display: flex; flex-wrap: wrap; gap: 4px 16px; }
    .toggle { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
    .note { font-size: 0.85em; padding: 6px 10px; border-radius: 8px; background: color-mix(in srgb, var(--vse-blocked) 16%, transparent); }
    .chart-wrap { width: 100%; overflow-x: auto; }
    .chart { width: 100%; min-width: 480px; height: 220px; display: block; }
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
    details.group { border: 1px solid var(--divider-color); border-radius: var(--vse-radius); padding: 4px 10px; }
    details.group summary { cursor: pointer; font-weight: 500; padding: 6px 0; }
    .field { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 6px 0; border-top: 1px solid var(--divider-color); }
    .field.col { flex-direction: column; align-items: stretch; }
    .flabel { font-size: 0.95em; }
    .fhelp { font-size: 0.78em; color: var(--secondary-text-color); }
    .num { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
    .unit { font-size: 0.8em; color: var(--secondary-text-color); }
    input[type="number"], input[type="text"], input[type="time"], select { font: inherit; padding: 4px 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
    input[type="number"] { width: 90px; }
    .tier { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .table-wrap { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; font-size: 0.85em; }
    th, td { text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--divider-color); }
    th.measured { border-top: 3px solid var(--vse-charge); } th.calc { border-top: 3px solid var(--vse-soc); }
    tr.bad td { color: var(--error-color, #c62828); }
    .mono { font-family: var(--code-font-family, monospace); font-size: 0.85em; word-break: break-all; }
    h4 { margin: 4px 0 0; font-weight: 500; }
    ul { margin: 0; padding-left: 18px; }
    li.block_all { color: var(--error-color, #c62828); } li.block_trading { color: var(--vse-sell); }
    .toast { position: sticky; bottom: 0; padding: 6px 16px; background: var(--secondary-background-color); font-size: 0.85em; }
    @media (max-width: 480px) { .body { padding: 10px; } .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .modebar button { font-size: 0.8em; padding: 8px 2px; } }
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
