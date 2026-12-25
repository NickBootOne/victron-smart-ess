/** Shapes of the backend snapshot (see coordinator.snapshot_dict). */
import type { HaLocale } from "./format";

export type Action = "charge" | "sell" | "idle" | "none";

export interface PlanSlot {
  start: string;
  end: string;
  buy: number | null;
  sell: number | null;
  action: Action;
  candidate: Action | null;
  reasons: string[];
  rejected: string[];
  margin: number | null;
  power_w: number;
  override: string | null;
  past: boolean;
  charge_limit_soc?: number | null;
}

export interface DaySavings {
  trading_eur: number;
  self_use_eur: number;
  wear_eur: number;
  net_eur: number;
  discharged_kwh: number;
  complete: boolean;
  /** Electricity cost with and without the battery; null for days before this was tracked. */
  cost_with_eur?: number | null;
  cost_without_eur?: number | null;
  cost_complete?: boolean;
}

export interface DaySummary {
  date: string;
  complete: boolean;
  slots: number;
  avg_buy: number | null;
  avg_sell: number | null;
  min_buy: number | null;
  max_buy: number | null;
  min_sell: number | null;
  max_sell: number | null;
  charge_quarters: number;
  sell_quarters: number;
  expected_margin_eur: number | null;
  no_charge_reason?: string | null;
  no_charge_value?: number | null;
  no_charge_limit?: number | null;
  charge_target_soc?: number | null;
  charge_target_reason?: string | null;
  expected_solar_kwh?: number | null;
}

export interface Plan {
  created: string;
  slots: PlanSlot[];
  days: DaySummary[];
  tomorrow_available: boolean;
  soc_forecast: [string, number][] | null;
  soc_eta?: { kind: "full" | "empty"; at: string; soc: number } | null;
  notes: string[];
}

export interface SafetyIssue {
  code: string;
  severity: "block_all" | "block_trading" | "warning";
  detail: string;
}

export interface Snapshot {
  entry_id: string;
  title: string;
  version: string;
  provider: string;
  control_method: string;
  settings: Record<string, any>;
  limits: Record<string, any>;
  overrides: Record<string, string>;
  actuator: Record<string, any>;
  last_error: string | null;
  time_zone: string;
  entities: {
    role: string;
    entity_id: string;
    state: string | null;
    unit: string | null;
    age_s: number | null;
    available: boolean;
  }[];
  /** Learned household use: whether each day type is ready, data basis, today's total. */
  consumption?: {
    ready: { weekday: boolean; weekend: boolean };
    days: { weekday: number; weekend: number };
    today_kwh: number | null;
  };
  /** Entity IDs of the integration's own sensors by key, for the more-info dialog. */
  sensors?: Record<string, string>;
  history: {
    days: Record<string, Record<string, number>>;
    fields: string[];
    /** Calculated battery savings per local day; missing for days before tracking. */
    savings?: Record<string, DaySavings | null>;
  };
  now?: string;
  decision?: {
    action: Action;
    setpoint_w: number | null;
    reason: string;
    controller: string;
    hold?: boolean; // idle, but the battery is kept while the house uses the grid
    blocked: string[];
    planned_action: Action;
  };
  safety?: { status: string; issues: SafetyIssue[] };
  readings?: Record<string, any>;
  prices?: Record<string, any>;
  plan?: Plan | null;
  next_charge?: PlanSlot | null;
  next_sell?: PlanSlot | null;
  executed?: Record<string, string>;
  /** Charge until full: status and whether the BMS charge current limit is configured. */
  /** Victron's own minimum SoC, including BatteryLife. */
  discharge_floor?: {
    status: string;
    blocked: boolean;
    battery_life: boolean;
    limit_soc: number | null;
    resume_soc: number | null;
  };
  full_charge?: {
    available: boolean;
    status: string;
    last_full: string | null;
    /** Measured last phases (minutes, oldest first) and the quarters planned from them. */
    taper_min?: number[];
    taper_quarters?: number;
  };
}

/** One quarter: what was planned and what really happened (websocket `review`). */
export interface ReviewRecord {
  start: string;
  end: string;
  buy: number | null;
  sell: number | null;
  planned_action: Action;
  planned_power_w: number | null;
  actual_action: Action | null;
  battery_w: number | null;
  soc_start: number | null;
  soc_end: number | null;
  simulated: boolean;
  causes: string[];
}

export interface ReviewDay {
  records: ReviewRecord[];
  summary: { quarters: number; as_planned: number; causes: [string, number][] };
}

export type ReviewReport = Record<"yesterday" | "today", ReviewDay>;

export interface CardConfig {
  type: string;
  entry_id?: string;
  view?: "full" | "overview" | "planning" | "settings" | "history" | "diagnostics";
  title?: string;
}

export interface HomeAssistant {
  connection: {
    subscribeMessage<T>(cb: (msg: T) => void, msg: Record<string, unknown>): Promise<() => void>;
    sendMessagePromise<T>(msg: Record<string, unknown>): Promise<T>;
  };
  callWS<T>(msg: Record<string, unknown>): Promise<T>;
  locale?: HaLocale;
  language?: string;
  user?: { is_admin: boolean };
  themes?: { darkMode?: boolean };
  states?: Record<string, { state: string } | undefined>;
  /** Translated state text (Home Assistant 2023.9+). */
  formatEntityState?: (stateObj: { state: string }) => string;
}
