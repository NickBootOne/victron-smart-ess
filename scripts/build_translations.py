"""Generate strings.json, translations/en.json, translations/nl.json and the entity role
names of the card (frontend/src/role-names.ts) from one source.

Keeping both languages side by side makes it hard to forget a translation.
Run: python scripts/build_translations.py
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT = REPO / "custom_components" / "victron_smart_ess"

# role: (name_en, name_nl, desc_en, desc_nl)
ROLE_TEXT = {
    "battery_soc": (
        "Battery state of charge (combined SoC)",
        "Accu-laadtoestand (gecombineerde SoC)",
        "REQUIRED · read · `sensor`, unit %. Combined battery SoC as reported by the GX. Example: `sensor.gx_device_dc_battery_charge` (Victron GX: system device → 'DC battery charge'). Without it nothing works: unknown SoC blocks all control.",
        "VERPLICHT · lezen · `sensor`, eenheid %. Gecombineerde accu-SoC zoals de GX die meldt. Voorbeeld: `sensor.gx_device_dc_battery_charge` (Victron GX: systeemapparaat → 'DC battery charge'). Zonder deze entiteit werkt niets: onbekende SoC blokkeert alle aansturing.",
    ),
    "grid_setpoint_temporary": (
        "Temporary AC grid setpoint (RAM)",
        "Tijdelijk AC-gridsetpoint (RAM)",
        "Recommended · WRITE · `number`, unit W. Victron hub4 `/Overrides/Setpoint`, kept in RAM (no flash wear). Victron GX integration: 'AC grid setpoint' – often disabled by default: Settings → Devices → GX device → entities → enable. Shows 'unknown' while inactive; that is normal. Cannot be used together with Dynamic ESS. Required for the temporary control method.",
        "Aanbevolen · SCHRIJVEN · `number`, eenheid W. Victron hub4 `/Overrides/Setpoint`, in RAM (geen slijtage van flashgeheugen). Victron GX-integratie: 'AC grid setpoint' – vaak standaard uitgeschakeld: Instellingen → Apparaten → GX-apparaat → entiteiten → inschakelen. Toont 'onbekend' zolang niet actief; dat is normaal. Niet te combineren met Dynamic ESS. Verplicht voor de tijdelijke aansturingsmethode.",
    ),
    "grid_setpoint_permanent": (
        "Permanent AC power setpoint",
        "Permanent AC-vermogenssetpoint",
        "Optional · WRITE only with the permanent method · `number`, unit W. `/Settings/CGwacs/AcPowerSetPoint` – the normal ESS grid setpoint, stored in flash. Example: `number.gx_device_ac_power_setpoint` (Victron GX: 'Grid setpoint'). With the temporary method it is only shown for reference.",
        "Optioneel · SCHRIJVEN alleen bij permanente methode · `number`, eenheid W. `/Settings/CGwacs/AcPowerSetPoint` – het normale ESS-gridsetpoint, opgeslagen in flash. Voorbeeld: `number.gx_device_ac_power_setpoint` (Victron GX: 'Grid setpoint'). Bij de tijdelijke methode alleen ter informatie.",
    ),
    "dess_mode": (
        "DESS mode",
        "DESS-modus",
        "Strongly recommended · read · `select`. Example: `select.gx_device_dess_mode`. Used to detect Victron Dynamic ESS; when DESS is active this integration never writes setpoints. Without it the conflict check is disabled.",
        "Sterk aanbevolen · lezen · `select`. Voorbeeld: `select.gx_device_dess_mode`. Detecteert Victron Dynamic ESS; als DESS actief is schrijft deze integratie nooit setpoints. Zonder deze entiteit is de conflictcontrole uitgeschakeld.",
    ),
    "ess_mode": (
        "ESS mode",
        "ESS-modus",
        "Optional · read · `select`. Choose 'ESS mode' (e.g. 'Optimized (without BatteryLife)'), not 'ESS mode (Hub4)', which only shows phase compensation. Example: `select.gx_device_ess_mode`. Shown on the dashboard; never changed automatically.",
        "Optioneel · lezen · `select`. Kies 'ESS mode' (bijv. 'Optimized (without BatteryLife)'), niet 'ESS mode (Hub4)', die alleen fasecompensatie toont. Voorbeeld: `select.gx_device_ess_mode`. Getoond op het dashboard; wordt nooit automatisch gewijzigd.",
    ),
    "active_soc_limit": (
        "Active SoC limit",
        "Actieve SoC-ondergrens",
        "Optional · read · `sensor`, unit %. Victron GX: 'Active SoC limit'. The SoC at which Victron stops discharging now; BatteryLife can raise it far above your own minimum. Used for the plan and the battery forecast; never written.",
        "Optioneel · lezen · `sensor`, eenheid %. Victron GX: 'Active SoC limit'. De SoC waarbij Victron nu stopt met ontladen; BatteryLife kan die ver boven je eigen minimum zetten. Gebruikt voor de planning en de accuverwachting; wordt niet geschreven.",
    ),
    "battery_life_state": (
        "BatteryLife state",
        "BatteryLife-status",
        "Optional · read · `sensor`. Victron GX: 'ESS BatteryLife state' (not 'ESS mode'). Shows on the dashboard when Victron blocks discharging or charges from the grid by itself; never written.",
        "Optioneel · lezen · `sensor`. Victron GX: 'ESS BatteryLife state' (niet 'ESS mode'). Laat op het dashboard zien wanneer Victron ontladen blokkeert of zelf vanuit het net laadt; wordt niet geschreven.",
    ),
    "max_feed_in": (
        "ESS maximum feed-in",
        "ESS maximaal terugleververmogen",
        "Optional · read · `number`/`sensor`, unit W. Victron GX: 'ESS maximum feed-in'. Displayed as active limit; never written.",
        "Optioneel · lezen · `number`/`sensor`, eenheid W. Victron GX: 'ESS maximum feed-in'. Getoond als actieve begrenzing; wordt niet geschreven.",
    ),
    "max_discharge": (
        "Maximum discharge power",
        "Maximaal ontlaadvermogen",
        "Optional · read · `number`/`sensor`, unit W. Victron GX: 'Maximum discharge power'. Displayed as active limit; never written.",
        "Optioneel · lezen · `number`/`sensor`, eenheid W. Victron GX: 'Maximum discharge power'. Getoond als actieve begrenzing; wordt niet geschreven.",
    ),
    "battery_power": (
        "Battery power",
        "Accuvermogen",
        "Optional · read · `sensor`, W or kW, positive = charging. Example: `sensor.gx_device_dc_battery_power`. Needed for battery throughput in the history; shows the real battery power next to the setpoint.",
        "Optioneel · lezen · `sensor`, W of kW, positief = laden. Voorbeeld: `sensor.gx_device_dc_battery_power`. Nodig voor accu-throughput in de historie; toont het werkelijke accuvermogen naast het setpoint.",
    ),
    "grid_power": (
        "Grid power (net import/export)",
        "Netvermogen (import/export)",
        "Optional · read · `sensor`, W or kW, positive = import. Example: `sensor.3_fase_meter_meterkast_power`. Monitoring and future dynamic grid limiting.",
        "Optioneel · lezen · `sensor`, W of kW, positief = import. Voorbeeld: `sensor.3_fase_meter_meterkast_power`. Bewaking en toekomstige dynamische netbegrenzing.",
    ),
    "pv_power": (
        "Solar production",
        "Zonneproductie",
        "Optional · read · `sensor`, W or kW. Example: `sensor.kwh_meter_pv_huawei_vermogen`. Shown on the dashboard.",
        "Optioneel · lezen · `sensor`, W of kW. Voorbeeld: `sensor.kwh_meter_pv_huawei_vermogen`. Getoond op het dashboard.",
    ),
    "solar_forecast_today": (
        "Expected solar energy today",
        "Verwachte zonne-energie vandaag",
        "Optional · read · `sensor`, kWh/Wh/MWh. Daily solar forecast, e.g. Forecast.Solar 'Estimated energy production - today' (`sensor.energy_production_today`) or Solcast 'Forecast today'. Used by solar-aware charging: on a sunny day grid charging stops earlier so the sun can fill the battery.",
        "Optioneel · lezen · `sensor`, kWh/Wh/MWh. Zonneverwachting voor de dag, bijv. Forecast.Solar 'Estimated energy production - today' (`sensor.energy_production_today`) of Solcast 'Forecast today'. Gebruikt door laden op zonneverwachting: op een zonnige dag stopt laden uit het net eerder, zodat de zon de accu kan vullen.",
    ),
    "solar_forecast_tomorrow": (
        "Expected solar energy tomorrow",
        "Verwachte zonne-energie morgen",
        "Optional · read · `sensor`, kWh/Wh/MWh. Same as above for tomorrow, e.g. `sensor.energy_production_tomorrow`. Without it tomorrow is planned on price only.",
        "Optioneel · lezen · `sensor`, kWh/Wh/MWh. Hetzelfde voor morgen, bijv. `sensor.energy_production_tomorrow`. Zonder deze entiteit wordt morgen alleen op prijs gepland.",
    ),
    "ev_charger_power": (
        "EV charger power",
        "Laadpaalvermogen",
        "Optional · read · `sensor`, W or kW. Example: `sensor.kwh_meter_laadpaal_vermogen`. Shown on the dashboard; prepared for grid capacity management.",
        "Optioneel · lezen · `sensor`, W of kW. Voorbeeld: `sensor.kwh_meter_laadpaal_vermogen`. Getoond op het dashboard; voorbereid op netcapaciteitsbeheer.",
    ),
    "grid_import_energy": (
        "Grid import meter (total)",
        "Netimportmeter (totaal)",
        "Optional · read · `sensor`, kWh (total increasing). Without it there is no import energy/cost history.",
        "Optioneel · lezen · `sensor`, kWh (oplopend totaal). Zonder deze meter geen historie van ingekochte energie/kosten.",
    ),
    "grid_export_energy": (
        "Grid export meter (total)",
        "Netexportmeter (totaal)",
        "Optional · read · `sensor`, kWh (total increasing). Without it there is no feed-in/revenue history.",
        "Optioneel · lezen · `sensor`, kWh (oplopend totaal). Zonder deze meter geen historie van teruglevering/opbrengsten.",
    ),
    "battery_soc_individual": (
        "Individual battery SoC (multiple)",
        "Individuele accu-SoC (meerdere)",
        "Optional · read · `sensor`, %. For parallel batteries: charging uses the HIGHEST, selling the LOWEST individual SoC. If one becomes unavailable, trading is blocked.",
        "Optioneel · lezen · `sensor`, %. Voor parallelle accu's: laden gebruikt de HOOGSTE, verkopen de LAAGSTE individuele SoC. Wordt er één onbeschikbaar, dan wordt handelen geblokkeerd.",
    ),
    "charge_current_limit": (
        "BMS charge current limit (CCL)",
        "BMS laadstroomlimiet (CCL)",
        "Optional · read · `sensor`, A. Maximum charge current the BMS allows; 0 A means the battery is full. Used for planning and for the switch 'Charge until completely full'. With several batteries, select the sensor of each battery. The BMS always stays in charge.",
        "Optioneel · lezen · `sensor`, A. Maximale laadstroom die de BMS toelaat; 0 A betekent dat de accu vol is. Gebruikt voor de planning en voor de schakelaar 'Laden tot echt vol'. Kies bij meerdere accu's de sensor van iedere accu. De BMS blijft altijd leidend.",
    ),
    "discharge_current_limit": (
        "BMS discharge current limit (DCL)",
        "BMS ontlaadstroomlimiet (DCL)",
        "Optional · read · `sensor`, A. Maximum discharge current the BMS allows, shown on the card. With several batteries, select the sensor of each battery.",
        "Optioneel · lezen · `sensor`, A. Maximale ontlaadstroom die de BMS toelaat, getoond op de kaart. Kies bij meerdere accu's de sensor van iedere accu.",
    ),
    "battery_voltage": (
        "Battery voltage",
        "Accuspanning",
        "Optional · read · `sensor`, V. Converts CCL/DCL into watts, for the card and for planning.",
        "Optioneel · lezen · `sensor`, V. Rekent CCL/DCL om naar watt, voor de kaart en de planning.",
    ),
    "battery_temperature": (
        "Battery temperature",
        "Accutemperatuur",
        "Optional · read · `sensor`, °C. Outside the configured range, trading is blocked.",
        "Optioneel · lezen · `sensor`, °C. Buiten het ingestelde bereik wordt handelen geblokkeerd.",
    ),
}

ENTITY_NAMES: dict[str, dict[str, tuple]] = {
    "sensor": {
        "current_action": (
            "Current action",
            "Huidige actie",
            {
                "charge": ("Charging", "Laden"),
                "sell": ("Selling", "Verkopen"),
                "idle": ("Normal ESS", "Normaal ESS"),
                "none": ("Not controlling", "Geen aansturing"),
            },
        ),
        "decision_reason": ("Decision reason", "Beslisreden", None),
        "controller": (
            "Responsible controller",
            "Verantwoordelijke controller",
            {
                "victron_smart_ess": ("Victron Smart ESS", "Victron Smart ESS"),
                "victron_ess": ("Victron ESS (normal)", "Victron ESS (normaal)"),
                "manual": ("Manual action", "Handmatige actie"),
                "dess": ("Victron Dynamic ESS", "Victron Dynamic ESS"),
            },
        ),
        "current_buy_price": ("Current buy price", "Actuele inkoopprijs", None),
        "current_sell_price": ("Current sell price", "Actuele terugleverprijs", None),
        "next_charge": ("Next charge", "Volgende laadactie", None),
        "next_sell": ("Next sell", "Volgende verkoopactie", None),
        "expected_margin": ("Expected margin today", "Verwachte marge vandaag", None),
        "target_grid_setpoint": ("Target grid setpoint", "Gewenst gridsetpoint", None),
        "planning": ("Planning", "Planning", None),
        "safety_status": (
            "Safety status",
            "Veiligheidsstatus",
            {
                "ok": ("OK", "OK"),
                "warning": ("Warning", "Waarschuwing"),
                "trading_blocked": ("Trading blocked", "Handel geblokkeerd"),
                "blocked": ("Control blocked", "Aansturing geblokkeerd"),
            },
        ),
        "available_energy": ("Available battery energy", "Beschikbare accu-energie", None),
        "price_status": ("Price data status", "Status prijsgegevens", None),
    },
    "binary_sensor": {
        "safety_problem": ("Safety problem", "Veiligheidsprobleem", None),
        "control_active": ("Active control", "Actieve aansturing", None),
        "tomorrow_prices": ("Tomorrow's prices available", "Prijzen voor morgen beschikbaar", None),
    },
    "number": {
        "charge_quarters": ("Charge quarters per day", "Laadkwartieren per dag", None),
        "sell_quarters": ("Sell quarters per day", "Verkoopkwartieren per dag", None),
        "absolute_charge_price": (
            "Absolute cheap charge price",
            "Absolute goedkope laadprijs",
            None,
        ),
        "minimum_margin": ("Minimum trading margin", "Minimale handelsmarge", None),
        "round_trip_efficiency": ("Round-trip efficiency", "Round-trip-rendement", None),
        "battery_wear_cost": ("Battery wear cost", "Accuslijtagekosten", None),
        "maximum_soc": ("Maximum charge SoC", "Maximale laad-SoC", None),
        "restart_charge_soc": ("Restart charging below SoC", "Herstart laden onder SoC", None),
        "minimum_discharge_soc": ("Minimum sell SoC", "Minimale verkoop-SoC", None),
        "restart_sell_soc": ("Restart selling from SoC", "Herstart verkopen vanaf SoC", None),
        "charge_power": ("Charge grid setpoint", "Laadsetpoint", None),
        "discharge_power": ("Sell power", "Verkoopvermogen", None),
        "normal_setpoint": ("Normal grid setpoint", "Normaal gridsetpoint", None),
    },
    "switch": {
        "market_trading": ("Market trading", "Markthandel", None),
        "auto_sell": ("Automatic selling", "Automatisch verkopen", None),
        "auto_charge": ("Automatic charging", "Automatisch laden", None),
        "simulation": ("Simulation mode", "Simulatiemodus", None),
        "solar_charging": ("Solar-aware charging", "Laden op zonneverwachting", None),
        "charge_until_full": ("Charge until completely full", "Laden tot echt vol", None),
    },
    "select": {
        "control_mode": ("Control mode", "Bedrijfsmodus", "control_mode"),
        "trading_strategy": ("Trading strategy", "Handelsstrategie", "strategy"),
    },
    "button": {
        "recalculate": ("Recalculate", "Herberekenen", None),
        "reset_settings": ("Reset settings to defaults", "Standaardinstellingen herstellen", None),
        "clear_overrides": (
            "Clear manual quarter overrides",
            "Handmatige kwartieraanpassingen wissen",
            None,
        ),
        "reset_consumption": (
            "Reset learned household use",
            "Geleerd huisverbruik wissen",
            None,
        ),
    },
}

OPTIONS = {
    "control_mode": {
        "auto": ("Automatic", "Automatisch"),
        "normal_ess": ("Normal ESS", "Normaal ESS"),
        "force_charge": ("Force charge", "Geforceerd laden"),
        "force_sell": ("Force sell", "Geforceerd verkopen"),
        "off": ("Off (no control)", "Uitgeschakeld"),
    },
    "strategy": {
        "max_self_consumption": ("Maximum self-consumption", "Maximaal eigen verbruik"),
        "balanced": ("Balanced", "Gebalanceerd"),
        "max_trading": ("Maximum market trading", "Maximale markthandel"),
        "cheap_charge_only": (
            "Charge below fixed price only",
            "Alleen laden onder vaste prijs",
        ),
        "manual": ("Fully manual", "Volledig handmatig"),
    },
    "provider": {
        "zonneplan": (
            "Zonneplan (Zonneplan ONE integration)",
            "Zonneplan (Zonneplan ONE-integratie)",
        ),
        "epex_spot": ("EPEX Spot (EPEX Spot integration)", "EPEX Spot (EPEX Spot-integratie)"),
        "generic": ("Generic price sensor", "Generieke prijssensor"),
    },
    "price_kind": {
        "market": ("Market price (apply tariff formula)", "Marktprijs (tariefformule toepassen)"),
        "consumer": ("All-in consumer price", "All-in consumentenprijs"),
    },
    "control_method": {
        "temporary": (
            "Temporary setpoint in RAM (recommended)",
            "Tijdelijk setpoint in RAM (aanbevolen)",
        ),
        "permanent": (
            "Permanent setpoint (flash, rate limited)",
            "Permanent setpoint (flash, begrensd)",
        ),
    },
    "review": {  # table in the last wizard step
        "role": ("Role", "Functie"),
        "entity": ("Entity", "Entiteit"),
        "value": ("Value", "Waarde"),
        "status": ("Status", "Status"),
        "ok": ("ok", "in orde"),
        "writable": ("ok (writable)", "in orde (schrijfbaar)"),
        "missing": ("required, missing", "verplicht, ontbreekt"),
        "not_configured": ("not used", "niet gebruikt"),
        "not_found": ("entity not found", "entiteit niet gevonden"),
        "unavailable": ("unavailable now", "nu niet beschikbaar"),
        "wrong_unit": ("unexpected unit, expected", "onverwachte eenheid, verwacht"),
    },
    "slot_action": {
        "auto": ("Automatic", "Automatisch"),
        "charge": ("Charge", "Laden"),
        "sell": ("Sell", "Verkopen"),
        "idle": ("Normal ESS", "Normaal ESS"),
        "block": ("Block", "Blokkeren"),
    },
}

ISSUES = {
    "dess_active": (
        "Victron Dynamic ESS is active",
        "Victron Dynamic ESS is actief",
        "{title}: Victron Dynamic ESS (DESS) is active. Victron Smart ESS does not write setpoints while DESS is in control. Turn DESS off on the GX if you want this integration to control the system, or disable the DESS check in the settings if you are sure.",
        "{title}: Victron Dynamic ESS (DESS) is actief. Victron Smart ESS schrijft geen setpoints zolang DESS de regie heeft. Schakel DESS uit op de GX als deze integratie moet aansturen, of schakel de DESS-controle uit in de instellingen als je het zeker weet.",
    ),
    "write_failures": (
        "Writing the grid setpoint fails",
        "Schrijven van het gridsetpoint mislukt",
        "{title}: writing to {entity} failed repeatedly. Active control is stopped. Check the Victron GX connection and that the entity is enabled.",
        "{title}: schrijven naar {entity} is herhaaldelijk mislukt. Actieve aansturing is gestopt. Controleer de verbinding met de Victron GX en of de entiteit ingeschakeld is.",
    ),
    "readback_mismatch": (
        "Grid setpoint feedback differs",
        "Terugmelding gridsetpoint wijkt af",
        "{title}: {entity} does not report the value that was written. Another controller (Node-RED, DESS, automation) may be writing too. Active control is stopped.",
        "{title}: {entity} meldt niet de geschreven waarde terug. Mogelijk schrijft een andere controller (Node-RED, DESS, automation) ook. Actieve aansturing is gestopt.",
    ),
    "setpoint_not_restored": (
        "Normal grid setpoint not restored",
        "Normaal gridsetpoint niet teruggezet",
        "{title}: simulation is on, but writing the normal setpoint to {entity} failed. The last charge or sell setpoint may still be active. The integration keeps trying; check the Victron GX connection and the grid setpoint on the GX.",
        "{title}: simulatie staat aan, maar het normale setpoint schrijven naar {entity} is mislukt. Het laatste laad- of verkoopsetpoint kan nog actief zijn. De integratie blijft het proberen; controleer de verbinding met de Victron GX en het gridsetpoint op de GX.",
    ),
    "setpoint_entity_unavailable": (
        "Grid setpoint entity unavailable",
        "Gridsetpoint-entiteit niet beschikbaar",
        "{title}: {entity} is unavailable. Active control is blocked until it is available again.",
        "{title}: {entity} is niet beschikbaar. Actieve aansturing is geblokkeerd tot de entiteit weer beschikbaar is.",
    ),
    "price_entity_missing": (
        "Price entity not found",
        "Prijsentiteit niet gevonden",
        "{title}: the price entity {entity} does not exist. Reconfigure the integration.",
        "{title}: de prijsentiteit {entity} bestaat niet. Configureer de integratie opnieuw.",
    ),
    "entities_missing": (
        "Configured entities not found",
        "Geconfigureerde entiteiten niet gevonden",
        "{title}: these entities do not exist (renamed or removed?): {entities}. Open the integration options to select them again.",
        "{title}: deze entiteiten bestaan niet (hernoemd of verwijderd?): {entities}. Open de integratie-opties om ze opnieuw te kiezen.",
    ),
    "zonneplan_outdated": (
        "Zonneplan ONE needs an update",
        "Zonneplan ONE moet bijgewerkt worden",
        "{title}: your version of Zonneplan ONE still calculates the feed-in prices for 2027 with the old terms. Those prices are not used, so nothing is sold automatically in those quarters. Update Zonneplan ONE to 2026.12.1 or newer in HACS and restart Home Assistant. This notice then disappears by itself.",
        "{title}: jouw versie van Zonneplan ONE berekent de terugleverprijzen voor 2027 nog met de oude voorwaarden. Die prijzen worden niet gebruikt, dus in die kwartieren wordt niets automatisch verkocht. Werk Zonneplan ONE in HACS bij naar 2026.12.1 of nieuwer en herstart Home Assistant. Deze melding verdwijnt daarna vanzelf.",
    ),
    "sell_price_missing": (
        "Feed-in prices are missing",
        "Terugleverprijzen ontbreken",
        "{title}: automatic selling is on, but your price source gives no feed-in price for some or all of the coming quarters. Nothing is sold automatically in those quarters. Check your price source, or choose another **Sell price model** on the card under Settings > Energy prices. If you do not want to sell, switch off automatic selling. This notice disappears by itself once it is solved.",
        "{title}: automatisch verkopen staat aan, maar je prijsbron geeft voor een deel van of alle komende kwartieren geen terugleverprijs. In die kwartieren wordt niets automatisch verkocht. Controleer je prijsbron, of kies op de kaart bij Instellingen > Energieprijzen een ander **Terugleverprijsmodel**. Wil je niet verkopen, zet automatisch verkopen dan uit. Deze melding verdwijnt vanzelf zodra dit is opgelost.",
    ),
}

FLOW = {
    "user": (
        "Energy price source",
        "Bron van de energieprijzen",
        "Choose where your energy prices come from. With Zonneplan, the wizard helps you get the **Zonneplan ONE** integration if you do not have it yet.",
        "Kies waar je energieprijzen vandaan komen. Bij Zonneplan helpt de wizard je aan de integratie **Zonneplan ONE** als je die nog niet hebt.",
    ),
    "init": (
        "Energy price provider",
        "Energieprijsprovider",
        "Choose where prices come from. Zonneplan needs the quarter-hour tariff sensor of the **Zonneplan ONE** integration.",
        "Kies waar de prijzen vandaan komen. Voor Zonneplan is de kwartiertariefsensor van de integratie **Zonneplan ONE** nodig.",
    ),
    "zonneplan_install": (
        "Zonneplan ONE is needed",
        "Zonneplan ONE is nodig",
        "Zonneplan prices come from **Zonneplan ONE**, a free integration by another developer. It is not installed yet.\n\n1. [Open Zonneplan ONE in HACS]({hacs_url}) and choose **Download**.\n2. Restart Home Assistant.\n3. [Add Zonneplan ONE]({setup_url}) and sign in to Zonneplan.\n4. Open Victron Smart ESS again; the price sensor is then filled in for you.\n\nThe Zonneplan integration that comes with Home Assistant is not enough: its sensors have no price forecast and no feed-in price.\n\nDoes this page come back after **Check again**? Then it is not ready yet.",
        "De prijzen van Zonneplan komen uit **Zonneplan ONE**, een gratis integratie van een andere ontwikkelaar. Die is nog niet geïnstalleerd.\n\n1. [Open Zonneplan ONE in HACS]({hacs_url}) en kies **Downloaden**.\n2. Herstart Home Assistant.\n3. [Voeg Zonneplan ONE toe]({setup_url}) en log in bij Zonneplan.\n4. Open Victron Smart ESS opnieuw; de prijssensor is dan al ingevuld.\n\nDe Zonneplan-integratie die bij Home Assistant hoort is niet genoeg: de sensoren daarvan hebben geen prijsprognose en geen terugleverprijs.\n\nKomt deze pagina terug na **Opnieuw controleren**? Dan is het nog niet klaar.",
    ),
    "zonneplan_setup": (
        "Set up Zonneplan ONE",
        "Stel Zonneplan ONE in",
        "Zonneplan ONE is installed but not set up yet.\n\n1. [Add Zonneplan ONE]({setup_url}) and sign in to Zonneplan. This opens in a new tab.\n2. Come back here and choose **Check again**.\n\nDoes this page come back after **Check again**? Then it is not ready yet.",
        "Zonneplan ONE is geïnstalleerd, maar nog niet ingesteld.\n\n1. [Voeg Zonneplan ONE toe]({setup_url}) en log in bij Zonneplan. Dit opent in een nieuw tabblad.\n2. Kom hier terug en kies **Opnieuw controleren**.\n\nKomt deze pagina terug na **Opnieuw controleren**? Dan is het nog niet klaar.",
    ),
    "zonneplan_waiting": (
        "Zonneplan ONE has no prices yet",
        "Zonneplan ONE heeft nog geen prijzen",
        "Zonneplan ONE is set up, but no electricity price sensor with a forecast was found.\n\n- Just added? Wait a minute and choose **Check again**.\n- Otherwise [open Zonneplan ONE]({integration_url}) and check that it has no error and that the sensor for the current quarter-hour electricity tariff is enabled.\n\nDoes this page come back after **Check again**? Then it is not ready yet.",
        "Zonneplan ONE is ingesteld, maar er is geen stroomprijssensor met een prognose gevonden.\n\n- Net toegevoegd? Wacht een minuut en kies **Opnieuw controleren**.\n- [Open anders Zonneplan ONE]({integration_url}) en controleer of er geen fout staat en of de sensor voor het huidige kwartiertarief is ingeschakeld.\n\nKomt deze pagina terug na **Opnieuw controleren**? Dan is het nog niet klaar.",
    ),
    "price_entity": (
        "Price sensor",
        "Prijssensor",
        "The matching sensor is filled in when it was found. Please check it.",
        "De juiste sensor is ingevuld als die is gevonden. Controleer hem even.",
    ),
    "provider_options": (
        "Price source details",
        "Details prijsbron",
        "Tell how the price entity must be interpreted. Market prices are turned into buy/sell prices with the tariff model (taxes, markups – configurable in the dashboard settings).",
        "Geef aan hoe de prijsentiteit gelezen moet worden. Marktprijzen worden met het tariefmodel omgerekend naar inkoop-/verkoopprijzen (belastingen, opslagen – instelbaar in de dashboardinstellingen).",
    ),
    "victron": (
        "Victron control",
        "Victron-aansturing",
        "Entities were detected automatically where possible – please check every field. Writable entities are only written in active mode; the integration starts in simulation mode.",
        "Entiteiten zijn waar mogelijk automatisch herkend – controleer ieder veld. Schrijfbare entiteiten worden alleen in actieve modus beschreven; de integratie start in simulatiemodus.",
    ),
    "measurements": (
        "Measurements (optional)",
        "Metingen (optioneel)",
        "Optional sensors. Features that need a missing sensor are disabled and explained on the dashboard.",
        "Optionele sensoren. Functies waarvoor een sensor ontbreekt worden uitgeschakeld en op het dashboard toegelicht.",
    ),
    "limits": (
        "Installation limits",
        "Installatielimieten",
        "Enter the REAL limits of your installation (inverters, main fuse, grid connection). Setpoints are always clamped to these values. Victron/BMS protections remain in charge. Active control is only possible after you confirm these limits.",
        "Vul de ECHTE limieten van je installatie in (omvormers, hoofdzekering, netaansluiting). Setpoints worden altijd hierop begrensd. Victron-/BMS-beveiligingen blijven leidend. Actieve aansturing is pas mogelijk nadat je deze limieten bevestigt.",
    ),
    "review": (
        "Review",
        "Controle",
        "Check the selected entities:\n\n{table}\n\n✅ ok · ⚠️ check · ⛔ problem · ➖ optional, not used.\n\nThe integration starts in **simulation mode**: it calculates everything but writes nothing to Victron until you turn simulation off.",
        "Controleer de gekozen entiteiten:\n\n{table}\n\n✅ in orde · ⚠️ controleren · ⛔ probleem · ➖ optioneel, niet gebruikt.\n\nDe integratie start in **simulatiemodus**: alles wordt berekend maar er wordt niets naar Victron geschreven tot je de simulatie uitschakelt.",
    ),
}

# Choices on the Zonneplan help pages.
MENU_TEXT = {
    "zonneplan_check": ("Check again", "Opnieuw controleren"),
    "price_entity": ("Choose a sensor myself", "Zelf een sensor kiezen"),
    "user": ("Choose another price source", "Andere prijsbron kiezen"),
    "init": ("Back to the price source", "Terug naar de prijsbron"),
}

FIELD_TEXT = {
    "name": (
        "Name",
        "Naam",
        "Name of this installation (shown on the device and the card).",
        "Naam van deze installatie (zichtbaar bij het apparaat en op de kaart).",
    ),
    "provider": (
        "Provider",
        "Provider",
        "Zonneplan, EPEX Spot or any price sensor.",
        "Zonneplan, EPEX Spot of een willekeurige prijssensor.",
    ),
    "price_entity": (
        "Price entity",
        "Prijsentiteit",
        "REQUIRED · `sensor`. Zonneplan: the sensor for the current quarter-hour electricity tariff. EPEX Spot: the Market Price sensor. Must contain a forecast for future quarters.",
        "VERPLICHT · `sensor`. Zonneplan: de sensor met het huidige kwartiertarief voor stroom. EPEX Spot: de Market Price-sensor. Moet een prognose voor komende kwartieren bevatten.",
    ),
    "sell_price_entity": (
        "Separate sell price entity",
        "Afzonderlijke verkoopprijsentiteit",
        "Optional · `sensor`. Only if your feed-in price comes from a different sensor. Used as provider feed-in price.",
        "Optioneel · `sensor`. Alleen als je terugleverprijs uit een andere sensor komt. Wordt gebruikt als terugleverprijs van de provider.",
    ),
    "price_kind": (
        "Price type",
        "Prijstype",
        "Market price (needs tax/markup settings) or all-in consumer price.",
        "Marktprijs (vereist belasting/opslag-instellingen) of all-in consumentenprijs.",
    ),
    "forecast_attribute": (
        "Forecast attribute(s)",
        "Prognose-attribuut/attributen",
        "Attribute with a list of prices, e.g. `raw_today, raw_tomorrow` (Nord Pool). Comma separated.",
        "Attribuut met een prijslijst, bijv. `raw_today, raw_tomorrow` (Nord Pool). Kommagescheiden.",
    ),
    "start_key": (
        "Start key",
        "Sleutel starttijd",
        "Key of the start time in each item (default `start`).",
        "Sleutel van de starttijd per item (standaard `start`).",
    ),
    "end_key": (
        "End key",
        "Sleutel eindtijd",
        "Key of the end time (default `end`; 1 hour assumed when missing).",
        "Sleutel van de eindtijd (standaard `end`; 1 uur indien ontbrekend).",
    ),
    "value_key": (
        "Value key",
        "Sleutel waarde",
        "Key of the price (default `value`).",
        "Sleutel van de prijs (standaard `value`).",
    ),
    "scale": (
        "Scale factor to EUR/kWh",
        "Schaalfactor naar EUR/kWh",
        "Only when the unit is not recognised, e.g. 0.01 for ct/kWh.",
        "Alleen als de eenheid niet herkend wordt, bijv. 0,01 voor ct/kWh.",
    ),
    "gx_device": (
        "Victron GX device",
        "Victron GX-apparaat",
        "Optional: restricts auto-detection to this GX device.",
        "Optioneel: beperkt automatische herkenning tot dit GX-apparaat.",
    ),
    "control_method": (
        "Control method",
        "Aansturingsmethode",
        "Temporary (RAM, recommended) writes the hub4 override and never touches flash. Permanent writes the normal ESS setpoint in flash – only if the temporary entity is not available. Changeable later.",
        "Tijdelijk (RAM, aanbevolen) schrijft de hub4-override en raakt het flashgeheugen niet. Permanent schrijft het normale ESS-setpoint in flash – alleen als de tijdelijke entiteit niet beschikbaar is. Later te wijzigen.",
    ),
    "battery_capacity_kwh": (
        "Usable battery capacity",
        "Bruikbare accucapaciteit",
        "Total usable capacity of all batteries, e.g. 32 kWh.",
        "Totale bruikbare capaciteit van alle accu's, bijv. 32 kWh.",
    ),
    "max_charge_power_w": (
        "Maximum charge grid setpoint",
        "Maximaal laadsetpoint",
        "Highest import setpoint ever written while charging.",
        "Hoogste importsetpoint dat tijdens laden geschreven wordt.",
    ),
    "max_discharge_power_w": (
        "Maximum sell power",
        "Maximaal verkoopvermogen",
        "Highest export ever requested while selling.",
        "Hoogste export die bij verkopen gevraagd wordt.",
    ),
    "max_grid_import_w": (
        "Maximum grid import",
        "Maximale netimport",
        "Limit of your grid connection / main fuse for import.",
        "Limiet van je netaansluiting/hoofdzekering voor import.",
    ),
    "max_grid_export_w": (
        "Maximum grid export",
        "Maximale netexport",
        "Allowed export of your grid connection.",
        "Toegestane teruglevering van je netaansluiting.",
    ),
    "confirmed": (
        "I confirm these limits are safe for my installation",
        "Ik bevestig dat deze limieten veilig zijn voor mijn installatie",
        "Without confirmation the integration stays in simulation.",
        "Zonder bevestiging blijft de integratie in simulatie.",
    ),
}

ERRORS = {
    "entity_not_found": ("Entity not found.", "Entiteit niet gevonden."),
    "no_price_data": (
        "No usable price forecast in this sensor. For Zonneplan, choose the quarter-hour tariff sensor of Zonneplan ONE.",
        "Geen bruikbare prijsprognose in deze sensor. Kies voor Zonneplan de kwartiertariefsensor van Zonneplan ONE.",
    ),
    "wrong_domain": ("Wrong entity type for this field.", "Verkeerd type entiteit voor dit veld."),
    "wrong_unit": ("Unexpected unit for this field.", "Onverwachte eenheid voor dit veld."),
    "writable_conflict": (
        "This writable entity is already used for another function.",
        "Deze schrijfbare entiteit wordt al voor een andere functie gebruikt.",
    ),
    "setpoint_required": (
        "The selected control method needs this setpoint entity.",
        "De gekozen aansturingsmethode vereist deze setpoint-entiteit.",
    ),
}

EXCEPTIONS = {
    "invalid_settings": ("Invalid settings: {errors}", "Ongeldige instellingen: {errors}"),
    "entry_not_found": (
        "No loaded Victron Smart ESS entry found.",
        "Geen geladen Victron Smart ESS-configuratie gevonden.",
    ),
}

SERVICES = {
    "set_mode": (
        "Set control mode",
        "Bedrijfsmodus instellen",
        "Change the control mode. Forced modes stop after the duration, at the SoC limit or on a safety issue.",
        "Wijzig de bedrijfsmodus. Geforceerde modi stoppen na de duur, bij de SoC-grens of bij een veiligheidsprobleem.",
        {
            "config_entry_id": ("Installation", "Installatie"),
            "mode": ("Mode", "Modus"),
            "duration": ("Duration", "Duur"),
        },
    ),
    "set_slot_override": (
        "Override a quarter",
        "Kwartier aanpassen",
        "Manually set or block the action of one quarter.",
        "Stel handmatig de actie van één kwartier in of blokkeer het.",
        {
            "config_entry_id": ("Installation", "Installatie"),
            "start": ("Quarter start", "Start kwartier"),
            "action": ("Action", "Actie"),
        },
    ),
    "clear_overrides": (
        "Clear overrides",
        "Aanpassingen wissen",
        "Remove all manual quarter overrides.",
        "Verwijder alle handmatige kwartieraanpassingen.",
        {"config_entry_id": ("Installation", "Installatie")},
    ),
    "recalculate": (
        "Recalculate",
        "Herberekenen",
        "Recalculate the plan now.",
        "Bereken de planning nu opnieuw.",
        {"config_entry_id": ("Installation", "Installatie")},
    ),
    "update_settings": (
        "Update settings",
        "Instellingen bijwerken",
        "Change trading settings (validated).",
        "Wijzig handelsinstellingen (gevalideerd).",
        {
            "config_entry_id": ("Installation", "Installatie"),
            "settings": ("Settings", "Instellingen"),
        },
    ),
}

VICTRON_FIELDS = [
    "gx_device",
    "control_method",
    "battery_soc",
    "grid_setpoint_temporary",
    "grid_setpoint_permanent",
    "dess_mode",
    "ess_mode",
    "active_soc_limit",
    "battery_life_state",
    "max_feed_in",
    "max_discharge",
]
MEASUREMENT_FIELDS = [
    "battery_power",
    "grid_power",
    "pv_power",
    "solar_forecast_today",
    "solar_forecast_tomorrow",
    "ev_charger_power",
    "grid_import_energy",
    "grid_export_energy",
    "battery_soc_individual",
    "charge_current_limit",
    "discharge_current_limit",
    "battery_voltage",
    "battery_temperature",
]
PROVIDER_FIELDS = ["price_kind", "forecast_attribute", "start_key", "end_key", "value_key", "scale"]
LIMIT_FIELDS = [
    "battery_capacity_kwh",
    "max_charge_power_w",
    "max_discharge_power_w",
    "max_grid_import_w",
    "max_grid_export_w",
    "confirmed",
]


def build(lang: int) -> dict:
    name_i, desc_i = (0, 2) if lang == 0 else (1, 3)

    def step(step_id: str, fields: list[str]) -> dict:
        texts = FLOW[step_id]
        out: dict = {"title": texts[lang], "description": texts[2 + lang]}
        if fields:
            out["data"] = {}
            out["data_description"] = {}
            for f in fields:
                t = ROLE_TEXT.get(f) or FIELD_TEXT[f]
                out["data"][f] = t[name_i]
                out["data_description"][f] = t[desc_i]
        return out

    def zonneplan_help(choices: list[str]) -> dict:
        menu = {k: MENU_TEXT[k][lang] for k in choices}
        return {
            k: {**step(k, []), "menu_options": menu}
            for k in ("zonneplan_install", "zonneplan_setup", "zonneplan_waiting")
        }

    errors = {k: v[lang] for k, v in ERRORS.items()}
    steps = {
        "provider_options": step("provider_options", PROVIDER_FIELDS),
        "victron": step("victron", VICTRON_FIELDS),
        "measurements": step("measurements", MEASUREMENT_FIELDS),
        "limits": step("limits", LIMIT_FIELDS),
        "review": step("review", []),
    }
    config = {
        "step": {
            "user": step("user", ["name", "provider"]),
            **zonneplan_help(["zonneplan_check", "price_entity", "user"]),
            "price_entity": step("price_entity", ["price_entity", "sell_price_entity"]),
            **steps,
        },
        "error": errors,
        "abort": {"already_configured": ["Already configured.", "Al geconfigureerd."][lang]},
    }
    options = {
        "step": {
            "init": step("init", ["provider", "price_entity", "sell_price_entity"]),
            **zonneplan_help(["zonneplan_check", "init"]),
            **steps,
        },
        "error": errors,
    }
    entity: dict = {}
    for platform, items in ENTITY_NAMES.items():
        entity[platform] = {}
        for key, (en, nl, extra) in items.items():
            item: dict = {"name": en if lang == 0 else nl}
            if isinstance(extra, dict):
                item["state"] = {k: v[lang] for k, v in extra.items()}
            elif isinstance(extra, str):
                item["state"] = {k: v[lang] for k, v in OPTIONS[extra].items()}
            entity[platform][key] = item
    return {
        "config": config,
        "options": options,
        "entity": entity,
        "selector": {
            k: {"options": {o: t[lang] for o, t in v.items()}} for k, v in OPTIONS.items()
        },
        "issues": {k: {"title": v[lang], "description": v[2 + lang]} for k, v in ISSUES.items()},
        "exceptions": {k: {"message": v[lang]} for k, v in EXCEPTIONS.items()},
        "services": {
            k: {
                "name": v[lang],
                "description": v[2 + lang],
                "fields": {f: {"name": t[lang], "description": t[lang]} for f, t in v[4].items()},
            }
            for k, v in SERVICES.items()
        },
    }


def role_names_ts() -> str:
    """Entity role names for the diagnostics tab of the card."""
    names = {k: {"en": v[0], "nl": v[1]} for k, v in ROLE_TEXT.items()}
    for key in ("price_entity", "sell_price_entity"):
        names[key] = {"en": FIELD_TEXT[key][0], "nl": FIELD_TEXT[key][1]}
    return (
        "// Generated by scripts/build_translations.py. Do not edit.\n"
        "export const ROLE_NAMES: Record<string, { en: string; nl: string }> = "
        + json.dumps(names, indent=2, ensure_ascii=False)
        + ";\n"
    )


def main() -> None:
    en, nl = build(0), build(1)
    dump = lambda d: json.dumps(d, indent=2, ensure_ascii=False) + "\n"  # noqa: E731
    (ROOT / "strings.json").write_text(dump(en), encoding="utf-8")
    (ROOT / "translations").mkdir(exist_ok=True)
    (ROOT / "translations" / "en.json").write_text(dump(en), encoding="utf-8")
    (ROOT / "translations" / "nl.json").write_text(dump(nl), encoding="utf-8")
    ts = REPO / "frontend" / "src" / "role-names.ts"
    ts.write_text(role_names_ts(), encoding="utf-8")


if __name__ == "__main__":
    main()
