/** Settings form definition. Validation happens in the backend (single source of truth). */

export type FieldType = "number" | "boolean" | "select" | "text" | "percent";

export interface SettingField {
  key: string; // dotted for tariff.* settings
  group: "strategy" | "battery" | "power" | "prices" | "advanced" | "notifications";
  type: FieldType;
  unit?: string;
  min?: number;
  max?: number;
  step?: number;
  options?: string[];
  label: { en: string; nl: string };
  help: { en: string; nl: string };
}

const f = (
  key: string,
  group: SettingField["group"],
  type: FieldType,
  label: [string, string],
  help: [string, string],
  extra: Partial<SettingField> = {},
): SettingField => ({ key, group, type, label: { en: label[0], nl: label[1] }, help: { en: help[0], nl: help[1] }, ...extra });

export const OPTION_LABELS: Record<string, { en: string; nl: string }> = {
  max_self_consumption: { en: "Maximum self-consumption", nl: "Maximaal eigen verbruik" },
  balanced: { en: "Balanced", nl: "Gebalanceerd" },
  max_trading: { en: "Maximum market trading", nl: "Maximale markthandel" },
  cheap_charge_only: { en: "Charge below fixed price only", nl: "Alleen laden onder vaste prijs" },
  manual: { en: "Fully manual", nl: "Volledig handmatig" },
  calendar_day: { en: "Per calendar day", nl: "Per kalenderdag" },
  rolling: { en: "Rolling 24 hours", nl: "Voortschrijdend 24 uur" },
  provider: { en: "Provider price (all-in)", nl: "Prijs van provider (all-in)" },
  formula: { en: "Formula", nl: "Formule" },
  provider_return: { en: "Provider feed-in price", nl: "Terugleverprijs van provider" },
  same_as_buy: { en: "Same as buy price (netting)", nl: "Gelijk aan inkoopprijs (saldering)" },
  consumer_excl_tax: { en: "Consumer price excl. energy tax", nl: "Consumentenprijs excl. energiebelasting" },
  market: { en: "Bare market price", nl: "Kale marktprijs" },
};

/** What the selected option does, shown below the select. */
export const OPTION_HELP: Record<string, { en: string; nl: string }> = {
  max_self_consumption: {
    en: "Charges in the cheapest quarters when that pays off later, and keeps the energy for your home. Never sells.",
    nl: "Laadt in de goedkoopste kwartieren als dat later genoeg oplevert, en bewaart de energie voor je huis. Verkoopt nooit.",
  },
  balanced: {
    en: "Charges in the cheapest quarters and sells in the most expensive ones, but only when selling is worth more than using the energy yourself.",
    nl: "Laadt in de goedkoopste kwartieren en verkoopt in de duurste, maar alleen als verkopen meer oplevert dan zelf gebruiken.",
  },
  max_trading: {
    en: "Sells as soon as the minimum margin is met, even when using the energy yourself is worth more.",
    nl: "Verkoopt zodra de minimale marge gehaald wordt, ook als zelf gebruiken meer waard is.",
  },
  cheap_charge_only: {
    en: "Charges only at or below the absolute cheap charge price. Ignores the margin and the cheapest quarters of the day. Never sells.",
    nl: "Laadt alleen op of onder de absolute goedkope laadprijs. Kijkt niet naar de marge of de goedkoopste kwartieren van de dag. Verkoopt nooit.",
  },
  manual: {
    en: "Does only what you set per quarter in Planning.",
    nl: "Doet alleen wat je zelf per kwartier instelt bij Planning.",
  },
};

export const SETTINGS: SettingField[] = [
  f("strategy", "strategy", "select", ["Strategy", "Strategie"], ["How charging and selling are balanced against own consumption.", "Hoe laden en verkopen worden afgewogen tegen eigen verbruik."], { options: ["max_self_consumption", "balanced", "max_trading", "cheap_charge_only", "manual"] }),
  f("horizon", "strategy", "select", ["Planning horizon", "Planningshorizon"], ["Plan per calendar day, or over the next 24 hours. Applies to the charge and sell quarters and to the charge target. Waiting for cheaper hours after midnight needs learned household use.", "Plan per kalenderdag, of over de komende 24 uur. Geldt voor de laad- en verkoopkwartieren en voor het laaddoel. Wachten op goedkopere uren na middernacht kan pas als het huisverbruik geleerd is."], { options: ["calendar_day", "rolling"] }),
  f("charge_quarters", "strategy", "number", ["Charge quarters", "Laadkwartieren"], ["Number of cheapest quarters selected for charging (max. charge duration).", "Aantal goedkoopste kwartieren voor laden (max. laadduur)."], { min: 0, max: 96, step: 1 }),
  f("sell_quarters", "strategy", "number", ["Sell quarters", "Verkoopkwartieren"], ["Number of most expensive quarters selected for selling (max. sell duration).", "Aantal duurste kwartieren voor verkopen (max. verkoopduur)."], { min: 0, max: 96, step: 1 }),
  f("absolute_charge_price", "strategy", "number", ["Absolute cheap charge price", "Absolute goedkope laadprijs"], ["At or below this buy price charging is allowed in any quarter (SoC limits still apply).", "Op of onder deze inkoopprijs mag in ieder kwartier geladen worden (SoC-grenzen blijven gelden)."], { unit: "€/kWh", min: -1, max: 1, step: 0.001 }),
  f("min_margin", "strategy", "number", ["Minimum margin", "Minimale marge"], ["Sell − buy / efficiency − wear must be at least this.", "Verkoop − inkoop / rendement − slijtage moet minstens dit zijn."], { unit: "€/kWh", min: 0, max: 1, step: 0.001 }),
  f("round_trip_efficiency", "strategy", "percent", ["Round-trip efficiency", "Round-trip-rendement"], ["Energy out / energy in of the battery system.", "Energie uit / energie in van het accusysteem."], { unit: "%", min: 50, max: 100, step: 1 }),
  f("battery_wear_cost", "strategy", "number", ["Battery wear cost", "Accuslijtagekosten"], ["Cost per kWh cycled, deducted from every margin.", "Kosten per gecyclede kWh, afgetrokken van iedere marge."], { unit: "€/kWh", min: 0, max: 0.5, step: 0.001 }),
  f("auto_charge", "strategy", "boolean", ["Automatic charging", "Automatisch laden"], ["Allow planned and cheap-price charging.", "Sta geplande en goedkope laadacties toe."]),
  f("auto_sell", "strategy", "boolean", ["Automatic selling", "Automatisch verkopen"], ["Allow planned selling. Cheap charging keeps working when off.", "Sta gepland verkopen toe. Goedkoop laden blijft werken als dit uit staat."]),
  f("max_charge_soc", "battery", "number", ["Maximum charge SoC", "Maximale laad-SoC"], ["Automatic and forced charging stop here, unless 'Charge until completely full' is on.", "Automatisch en geforceerd laden stoppen hier, behalve als 'Laden tot echt vol' aan staat."], { unit: "%", min: 0, max: 100, step: 1 }),
  f("restart_charge_soc", "battery", "number", ["Restart charging below", "Herstart laden onder"], ["A new charge action only starts below this SoC.", "Een nieuwe laadactie start alleen onder deze SoC."], { unit: "%", min: 0, max: 100, step: 1 }),
  f("min_sell_soc", "battery", "number", ["Minimum sell SoC", "Minimale verkoop-SoC"], ["Selling stops here (energy reserve for own use).", "Verkopen stopt hier (energiereserve voor eigen gebruik)."], { unit: "%", min: 0, max: 100, step: 1 }),
  f("restart_sell_soc", "battery", "number", ["Restart selling from", "Herstart verkopen vanaf"], ["A new sell action only starts at or above this SoC.", "Een nieuwe verkoopactie start pas vanaf deze SoC."], { unit: "%", min: 0, max: 100, step: 1 }),
  f("solar_charging", "battery", "boolean", ["Solar-aware charging", "Laden op zonneverwachting"], ["Charge more from the grid on dark days and leave room for the sun on sunny days. Needs a solar forecast sensor (configure the integration).", "Laad meer uit het net op donkere dagen en laat ruimte voor de zon op zonnige dagen. Vereist een zonneverwachtingssensor (integratie configureren)."]),
  f("solar_daytime_use_kwh", "battery", "number", ["Daytime use covered by solar", "Dagverbruik gedekt door zon"], ["Household use while the sun shines. Only solar above this fills the battery.", "Huisverbruik terwijl de zon schijnt. Alleen zon boven dit verbruik vult de accu."], { unit: "kWh", min: 0, max: 200, step: 0.5 }),
  f("solar_min_charge_soc", "battery", "number", ["Lowest charge target on sunny days", "Laagste laaddoel op zonnige dagen"], ["Grid charging never stops below this SoC because of expected sun.", "Laden uit het net stopt nooit onder deze SoC vanwege verwachte zon."], { unit: "%", min: 0, max: 100, step: 1 }),
  f("consumption_planning", "battery", "boolean", ["Plan with learned household use", "Plannen met geleerd huisverbruik"], ["The integration learns your household use per quarter. With this on, the SoC forecast shows when the battery runs low, and the balanced strategy keeps energy for the house instead of selling it when buying it back later costs more. Has no effect until enough days are learned.", "De integratie leert je huisverbruik per kwartier. Met deze optie toont de SoC-verwachting wanneer de accu leeg raakt, en houdt de gebalanceerde strategie energie vast voor het huis in plaats van die te verkopen als later terugkopen meer kost. Werkt pas als er genoeg dagen geleerd zijn."]),
  f("battery_floor_soc", "battery", "number", ["Lowest battery SoC", "Laagste accu-SoC"], ["The SoC at which your Victron stops discharging for the house (ESS minimum SoC). Used for the forecast and the reserve for the house only; it changes nothing on the Victron.", "De SoC waarbij je Victron stopt met ontladen voor het huis (ESS minimale SoC). Alleen gebruikt voor de verwachting en de reserve voor het huis; verandert niets aan de Victron."], { unit: "%", min: 0, max: 100, step: 1 }),
  f("solar_fill_min_margin", "battery", "number", ["Minimum gain for the charge target", "Minimale winst voor het laaddoel"], ["A quarter is only charged for the charge target when it saves at least this per kWh compared with buying later (after efficiency loss and wear). 0 = also charge when it only breaks even.", "Een kwartier wordt alleen voor het laaddoel geladen als het minstens dit per kWh bespaart ten opzichte van later inkopen (na rendementsverlies en slijtage). 0 = ook laden als het alleen quitte speelt."], { unit: "€/kWh", min: 0, max: 1, step: 0.005 }),
  f("battery_min_temp_c", "battery", "number", ["Minimum battery temperature", "Minimale accutemperatuur"], ["Trading is blocked below (needs temperature sensor).", "Handel wordt eronder geblokkeerd (vereist temperatuursensor)."], { unit: "°C", min: -30, max: 30, step: 1 }),
  f("battery_max_temp_c", "battery", "number", ["Maximum battery temperature", "Maximale accutemperatuur"], ["Trading is blocked above.", "Handel wordt erboven geblokkeerd."], { unit: "°C", min: 20, max: 80, step: 1 }),
  f("normal_setpoint_w", "power", "number", ["Normal grid setpoint", "Normaal gridsetpoint"], ["Setpoint for normal ESS operation (negative = slight export).", "Setpoint voor normaal ESS-bedrijf (negatief = lichte teruglevering)."], { unit: "W", min: -10000, max: 10000, step: 10 }),
  f("charge_power_w", "power", "number", ["Charge setpoint", "Laadsetpoint"], ["Grid import target while charging. Not the battery power.", "Netimportdoel tijdens laden. Niet het accuvermogen."], { unit: "W", min: 0, max: 50000, step: 100 }),
  f("charge_house_load_w", "power", "number", ["Household use while charging", "Huisverbruik tijdens laden"], ["Expected household use during a charge quarter. The house takes this from the charge setpoint first, so the battery gets the rest. Used to plan enough quarters; the setpoint itself does not change.", "Verwacht huisverbruik tijdens een laadkwartier. Het huis neemt dit eerst van het laadsetpoint, de accu krijgt de rest. Wordt gebruikt om genoeg kwartieren te plannen; het setpoint zelf verandert niet."], { unit: "W", min: 0, max: 50000, step: 100 }),
  f("sell_power_w", "power", "number", ["Sell power", "Verkoopvermogen"], ["Grid export target while selling.", "Netexportdoel tijdens verkopen."], { unit: "W", min: 0, max: 50000, step: 100 }),
  f("force_max_minutes", "power", "number", ["Max. forced action duration", "Max. duur geforceerde actie"], ["Forced charge/sell stops automatically after this time.", "Geforceerd laden/verkopen stopt automatisch na deze tijd."], { unit: "min", min: 5, max: 1440, step: 5 }),
  f("tariff.buy_model", "prices", "select", ["Buy price model", "Inkoopprijsmodel"], ["All-in price from the provider, or a formula from the market price.", "All-in prijs van de provider, of een formule op de marktprijs."], { options: ["provider", "formula"] }),
  f("tariff.sell_model", "prices", "select", ["Sell price model", "Terugleverprijsmodel"], ["Used when netting is not active. Zonneplan: 'provider feed-in price' uses the integration's return_price.", "Gebruikt als saldering niet actief is. Zonneplan: 'terugleverprijs van provider' gebruikt de return_price van de integratie."], { options: ["provider_return", "consumer_excl_tax", "same_as_buy", "formula", "market"] }),
  f("tariff.netting_enabled", "prices", "boolean", ["Netting (salderingsregeling)", "Salderingsregeling"], ["While active the sell price equals the buy price.", "Zolang actief is de terugleverprijs gelijk aan de inkoopprijs."]),
  f("tariff.netting_end", "prices", "text", ["Netting ends on", "Saldering eindigt op"], ["First day without netting (NL: 2027-01-01).", "Eerste dag zonder saldering (NL: 2027-01-01)."]),
  f("tariff.vat_rate", "prices", "percent", ["VAT", "Btw"], ["VAT rate used in formulas.", "Btw-tarief in formules."], { unit: "%", min: 0, max: 50, step: 1 }),
  f("tariff.energy_tax", "prices", "number", ["Energy tax (excl. VAT)", "Energiebelasting (excl. btw)"], ["Used by the buy formula only. Enter the current rate yourself.", "Alleen voor de inkoopformule. Vul zelf het actuele tarief in."], { unit: "€/kWh", min: 0, max: 1, step: 0.0001 }),
  f("tariff.buy_markup", "prices", "number", ["Supplier markup buy (excl. VAT)", "Leveranciersopslag inkoop (excl. btw)"], ["Added to the market price in the buy formula.", "Opgeteld bij de marktprijs in de inkoopformule."], { unit: "€/kWh", min: -1, max: 1, step: 0.0001 }),
  f("tariff.sell_markup", "prices", "number", ["Markup sell (excl. VAT)", "Opslag teruglevering (excl. btw)"], ["Added to the market price in the sell formula.", "Opgeteld bij de marktprijs in de terugleverformule."], { unit: "€/kWh", min: -1, max: 1, step: 0.0001 }),
  f("tariff.sell_vat", "prices", "boolean", ["VAT on feed-in", "Btw over teruglevering"], ["Apply VAT in the sell formula.", "Btw toepassen in de terugleverformule."]),
  f("tariff.sell_bonus_factor", "prices", "number", ["Feed-in bonus factor", "Terugleverbonusfactor"], ["Multiplier for positive feed-in prices (e.g. 1.1).", "Vermenigvuldiger voor positieve terugleverprijzen (bijv. 1,1)."], { min: 0.5, max: 2, step: 0.01 }),
  f("tariff.sell_fee", "prices", "number", ["Feed-in costs", "Terugleverkosten"], ["Deducted from every sell price.", "Afgetrokken van iedere terugleverprijs."], { unit: "€/kWh", min: 0, max: 1, step: 0.0001 }),
  f("tariff.battery_tax_correction", "prices", "number", ["Battery tax correction", "Belastingcorrectie thuisbatterij"], ["Reserved for future storage tax rules; deducted from sell prices.", "Gereserveerd voor toekomstige belastingregels; afgetrokken van terugleverprijzen."], { unit: "€/kWh", min: -1, max: 1, step: 0.0001 }),
  f("dess_check", "advanced", "boolean", ["DESS conflict check", "DESS-conflictcontrole"], ["Never control while Victron Dynamic ESS is active.", "Nooit aansturen zolang Victron Dynamic ESS actief is."]),
  f("max_sensor_age_s", "advanced", "number", ["Maximum sensor age", "Maximale leeftijd sensorgegevens"], ["Older SoC readings block control (watchdog).", "Oudere SoC-metingen blokkeren de aansturing (watchdog)."], { unit: "s", min: 30, max: 3600, step: 10 }),
  f("refresh_interval_s", "advanced", "number", ["RAM setpoint refresh", "RAM-setpoint verversen"], ["How often an active temporary setpoint is rewritten.", "Hoe vaak een actief tijdelijk setpoint opnieuw geschreven wordt."], { unit: "s", min: 5, max: 120, step: 1 }),
  f("setpoint_deadband_w", "advanced", "number", ["Setpoint deadband", "Setpoint-dode zone"], ["Smaller changes are not written (prevents oscillation).", "Kleinere wijzigingen worden niet geschreven (voorkomt oscillatie)."], { unit: "W", min: 0, max: 1000, step: 10 }),
  f("readback_tolerance_w", "advanced", "number", ["Feedback tolerance", "Tolerantie terugmelding"], ["Allowed difference between written and reported setpoint.", "Toegestaan verschil tussen geschreven en teruggemeld setpoint."], { unit: "W", min: 10, max: 2000, step: 10 }),
  f("max_write_failures", "advanced", "number", ["Failures before blocking", "Fouten voor blokkade"], ["Consecutive write/feedback failures that stop active control.", "Opeenvolgende schrijf-/terugmeldfouten die actieve aansturing stoppen."], { min: 1, max: 20, step: 1 }),
  f("notify_target", "notifications", "text", ["Notification target", "Notificatiedoel"], ["A notify entity (notify.xxx) or notify service name (e.g. mobile_app_phone).", "Een notify-entiteit (notify.xxx) of notify-dienstnaam (bijv. mobile_app_telefoon)."]),
];

export const NOTIFY_EVENTS: { key: string; en: string; nl: string }[] = [
  { key: "charge_start", en: "Charging started", nl: "Laden gestart" },
  { key: "charge_stop", en: "Charging stopped", nl: "Laden gestopt" },
  { key: "sell_start", en: "Selling started", nl: "Verkopen gestart" },
  { key: "sell_stop", en: "Selling stopped", nl: "Verkopen gestopt" },
  { key: "negative_price", en: "Negative prices", nl: "Negatieve prijzen" },
  { key: "max_soc_reached", en: "Maximum SoC reached", nl: "Maximale SoC bereikt" },
  { key: "battery_full", en: "Battery completely full", nl: "Accu echt vol" },
  { key: "min_sell_soc_reached", en: "Minimum sell SoC reached", nl: "Minimale verkoop-SoC bereikt" },
  { key: "sensor_unavailable", en: "Sensors unavailable", nl: "Sensoren onbeschikbaar" },
  { key: "communication_error", en: "Communication errors", nl: "Communicatiestoringen" },
  { key: "action_blocked", en: "Blocked actions", nl: "Geblokkeerde acties" },
  { key: "safety_issue", en: "Safety issues", nl: "Veiligheidsproblemen" },
  { key: "recovered", en: "Recovery after a fault", nl: "Herstel na storing" },
];

export function getSetting(settings: Record<string, any>, key: string): any {
  return key.split(".").reduce((obj, part) => (obj ? obj[part] : undefined), settings);
}

/** Build the partial update payload for one changed field. */
export function changePayload(field: SettingField, raw: any): Record<string, any> {
  let value = raw;
  if (field.type === "number" || field.type === "percent") {
    value = Number(raw);
    if (field.type === "percent") value = value / 100;
    if (field.step !== undefined && Number.isInteger(field.step) && field.type === "number") value = Math.round(value);
  }
  if (field.key.startsWith("tariff.")) return { tariff: { [field.key.slice(7)]: value } };
  return { [field.key]: value };
}
