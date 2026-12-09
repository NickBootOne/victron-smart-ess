/** GUI editor for the card (no YAML needed). */

import { LitElement, css, html, type TemplateResult } from "lit";
import { langOf, t } from "./localize";
import type { CardConfig, HomeAssistant } from "./types";

const VIEWS = ["full", "overview", "planning", "settings", "history", "diagnostics"] as const;

export class VictronSmartEssCardEditor extends LitElement {
  static override properties = {
    hass: { attribute: false },
    _config: { state: true },
    _entries: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: CardConfig;
  private _entries: { entry_id: string; title: string }[] = [];

  setConfig(config: CardConfig): void {
    this._config = config;
  }

  override connectedCallback(): void {
    super.connectedCallback();
    this._load();
  }

  private async _load(): Promise<void> {
    if (!this.hass) return;
    try {
      this._entries = await this.hass.callWS({ type: "victron_smart_ess/entries" });
    } catch {
      this._entries = [];
    }
  }

  protected override updated(changed: Map<string, unknown>): void {
    if (changed.has("hass") && !this._entries.length) this._load();
  }

  private _set(key: keyof CardConfig, value: string): void {
    if (!this._config) return;
    const config = { ...this._config, [key]: value || undefined };
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }

  protected override render(): TemplateResult {
    const lang = langOf(this.hass?.locale?.language ?? this.hass?.language);
    const c = this._config ?? ({ type: "custom:victron-smart-ess-card" } as CardConfig);
    return html`
      <label>${t(lang, "editor.entry")}
        <select @change=${(e: Event) => this._set("entry_id", (e.target as HTMLSelectElement).value)}>
          <option value="" ?selected=${!c.entry_id}>—</option>
          ${this._entries.map((e) => html`<option value=${e.entry_id} ?selected=${c.entry_id === e.entry_id}>${e.title}</option>`)}
        </select>
      </label>
      <label>${t(lang, "editor.view")}
        <select @change=${(e: Event) => this._set("view", (e.target as HTMLSelectElement).value)}>
          ${VIEWS.map((v) => html`<option value=${v} ?selected=${(c.view ?? "full") === v}>${v === "full" ? t(lang, "view.full") : t(lang, `tab.${v}`)}</option>`)}
        </select>
      </label>
      <label>${t(lang, "editor.title")}
        <input type="text" .value=${c.title ?? ""} @change=${(e: Event) => this._set("title", (e.target as HTMLInputElement).value)} />
      </label>
    `;
  }

  static override styles = css`
    :host { display: flex; flex-direction: column; gap: 12px; }
    label { display: flex; flex-direction: column; gap: 4px; font-size: 0.9em; }
    select, input { font: inherit; padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  `;
}

if (!customElements.get("victron-smart-ess-card-editor")) {
  customElements.define("victron-smart-ess-card-editor", VictronSmartEssCardEditor);
}
