# Victron Smart ESS

![Victron Smart ESS — accu met bliksem tussen goedkope en dure prijsbalken](https://raw.githubusercontent.com/NickBootOne/victron-smart-ess/main/brand/icon.png)

[![CI](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/ci.yml)
[![Release](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/release.yml/badge.svg)](https://github.com/NickBootOne/victron-smart-ess/actions/workflows/release.yml)
[![GitHub release](https://img.shields.io/github/v/release/NickBootOne/victron-smart-ess?sort=date&display_name=tag)](https://github.com/NickBootOne/victron-smart-ess/releases/latest)

[English README](README.md) · [Issues](https://github.com/NickBootOne/victron-smart-ess/issues) · [Releases](https://github.com/NickBootOne/victron-smart-ess/releases)

*Slim energiebeheer voor Home Assistant.* Laad en ontlaad een **Victron ESS**-accu op basis van
dynamische energieprijzen, volledig via de Home Assistant-interface: geen YAML, template-sensoren,
scripts of extra kaarten. Actuele versie: **2026.12.21**.

> [!IMPORTANT]
> Elke nieuwe installatie start in **simulatiemodus**. De planning en beslissingen worden berekend
> en getoond, maar er wordt niets naar je Victron-systeem geschreven totdat je de installatielimieten
> hebt bevestigd en simulatie zelf uitzet. De integratie is met unit- en integratietests getest, maar
> nog niet op veel echte installaties gevalideerd.

## De dashboardkaart

**Zie in één oogopslag je hele dag, en neem het over wanneer je wilt.** Het tabblad Planning toont
elk kwartier van vandaag en morgen: de prijsbalken, welke kwartieren laden (groen) en verkopen
(oranje), en het verwachte accuniveau. Tik op een kwartier om te zien waarom het gekozen is, en zet
het met één tik op *Laden*, *Verkopen*, *Normaal* of *Blokkeren*. In het voorbeeld hieronder zijn de
kwartieren van 22:00 tot 23:00 met de hand toegevoegd om de accu bij een avonddip bij te laden.

![Tabblad Planning: prijsgrafiek per kwartier met geplande laad- en verkoopkwartieren, en een handmatig ingepland laadkwartier om 22:00](https://raw.githubusercontent.com/NickBootOne/victron-smart-ess/main/docs/images/planning-nl.png)

<p align="center">
  <img src="https://raw.githubusercontent.com/NickBootOne/victron-smart-ess/main/docs/images/overview-nl.png" alt="Tabblad Overzicht: huidige actie, laadtoestand, vermogens, prijzen, volgende laad- en verkoopmoment, systeemstatus en bediening" width="420">
</p>

Het tabblad Overzicht toont wat de accu nu doet en waarom, het volgende laad- en verkoopmoment, de
systeemstatus en de bediening. De schermafbeeldingen komen uit de ingebouwde testinstallatie met een
gesimuleerd Victron-systeem (zie [dev/README.md](dev/README.md)).

Het icoon in deze README gebruikt een volledige openbare URL, zodat HACS het ook kan tonen. Het eigen
integratie-icoon wordt meegeleverd in de lokale brand-map en is zichtbaar in Home Assistant vanaf
**2026.3** (na een update kan een browser-/appverversing nodig zijn vanwege afbeeldingscaching). Een
ontbrekend icoon in de HACS-lijst is een bekend HACS-probleem, zie
[HACS #5171](https://github.com/hacs/integration/issues/5171). Het icoon is een eigen ontwerp, geen
Victron- of Home Assistant-logo.

## Functies

- **Begeleide installatie**: Victron GX-entiteiten en de prijssensor worden automatisch gevonden en
  jij bevestigt ze. Bij elk veld staat wat de entiteit is, de eenheid, of hij verplicht is en wat je
  mist zonder. Verkeerde domeinen, eenheden en dubbel gebruikte schrijfbare entiteiten worden geweigerd.
- **Directe Zonneplan ONE-ondersteuning** (kwartierprijzen, inclusief de schaal van 10.000.000 en de
  terugleververgoeding `return_price`), plus **EPEX Spot** en elke **generieke prijssensor**.
- **Instelbaar tariefmodel**: prijzen van de leverancier of een formule met btw, opslagen,
  energiebelasting, salderen tot een instelbare einddatum en terugleverkosten of -bonus.
- **Planning per kwartier** voor vandaag en morgen: goedkoopste laadkwartieren, beste
  verkoopkwartieren, een margecontrole op basis van energie (één prijspiek rechtvaardigt geen uren
  laden), een absolute goedkope-prijsregel en meer laadvermogen bij negatieve prijzen.
- **Strategieën**: gebalanceerd, maximaal eigen verbruik, maximaal handelen, alleen goedkoop laden en
  handmatig; geblokkeerde tijdvakken en handmatige keuzes per kwartier.
- **Laden op zonneverwachting** (optioneel): met een zonneverwachting per dag (bijvoorbeeld
  Forecast.Solar of Solcast) laadt de accu op donkere dagen voller uit het net en blijft er op
  zonnige dagen ruimte voor de zon.
- **Laden tot echt vol** (optionele schakelaar): de geplande laadkwartieren laden eenmalig door tot
  de BMS geen laadstroom meer toelaat (0 A). Daarna gaat de schakelaar vanzelf uit.
- **Regelmodi**: automatisch, normaal ESS, geforceerd laden, geforceerd verkopen (met tijdslimiet) en
  uit. Automatisch laden en automatisch verkopen zijn los uit te zetten.
- **Elke beslissing wordt uitgelegd**: de kaart en entiteiten tonen waarom een kwartier gekozen of
  afgewezen is.
- **Dashboardkaart** met tabbladen Overzicht, Planning (interactieve grafiek), Instellingen,
  Geschiedenis en Diagnose, een GUI-editor, licht/donker thema en Nederlandse/Engelse tekst.

## Veiligheid

- Een onbekende of verouderde SoC telt nooit als 0 %, ontbrekende prijzen nooit als € 0: regelen of
  handelen wordt dan geblokkeerd en het normale netsetpoint wordt teruggezet.
- Een actieve Victron **Dynamic ESS** blokkeert alle regeling; de integratie wijzigt nooit de DESS-
  of ESS-modus, BMS-instellingen of andere installatie-instellingen.
- Mislukte schrijfacties en het teruglezen van het setpoint worden gecontroleerd. Problemen staan
  onder **Instellingen → Reparaties** en optioneel als melding.
- Geforceerde modi stoppen na een instelbare tijd of bij het bereiken van de SoC-grens.

Victron, het BMS en de beveiligingen van je elektrische installatie gaan altijd voor. Software kan
geen veiligheidsacties garanderen als de verbinding met het GX-apparaat wegvalt. Controleer of je
omvormer, accu en netaansluiting geschikt zijn voor de vermogens die je instelt.

## Vereisten

- Home Assistant **2026.1 of nieuwer** (icoon in de interface vanaf 2026.3).
- Een Victron GX-apparaat in Home Assistant, bijvoorbeeld via de **Victron GX**-integratie
  (`victron_gx`), met minimaal de SoC-sensor en een schrijfbaar netsetpoint (`number`).
- ESS-modus op de GX en **Dynamic ESS uitgeschakeld**.
- Een prijsintegratie: **Zonneplan ONE** (HACS), **EPEX Spot** of een sensor met een prijsprognose.
  De Zonneplan-integratie in Home Assistant zelf heeft geen prognose en werkt daarom niet.
  Nog geen Zonneplan ONE? De installatiewizard helpt je die te installeren.

## Installatie

[![Open je Home Assistant en open deze repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NickBootOne&repository=victron-smart-ess&category=integration)

1. Open HACS → menu **⋮** → **Aangepaste repositories**.
2. Voeg `https://github.com/NickBootOne/victron-smart-ess` toe als type **Integratie**.
3. Zoek **Victron Smart ESS**, open hem en download hem.
4. Herstart Home Assistant volledig.
5. Ga naar **Instellingen → Apparaten en diensten → Integratie toevoegen → Victron Smart ESS**.

Nieuwe versies verschijnen onder **Instellingen → Updates**, met release-informatie in het Nederlands
en Engels.

Handmatig: download `victron_smart_ess.zip` uit de
[nieuwste release](https://github.com/NickBootOne/victron-smart-ess/releases/latest), pak hem uit in
`/config/custom_components/victron_smart_ess/` (met `manifest.json` direct in die map) en herstart
Home Assistant.

## Instellen

De wizard loopt door **prijsbron → GX-apparaat en regelmethode → metingen → installatielimieten →
controle**. Er wordt pas iets opgeslagen als je de controlestap bevestigt. Via **Configureren** kun je
alles later aanpassen.

| Regelmethode | Victron-pad | Toelichting |
|---|---|---|
| Tijdelijk (aanbevolen) | `/Overrides/Setpoint` | Alleen in RAM, ververst zolang actief; bij stoppen wordt het normale setpoint teruggeschreven |
| Permanent | `/Settings/CGwacs/AcPowerSetPoint` | Opgeslagen in flash; alleen bij wijziging en maximaal eens per minuut geschreven |

## Dashboardkaart

De kaart zit in de integratie en wordt automatisch geregistreerd.

1. Bewerk je dashboard → **Kaart toevoegen** → zoek **Victron Smart ESS**.
2. Kies in de editor de installatie en de weergave (alle tabbladen of één tabblad).

Klik op een kwartier in de planning voor de prijzen, het vermogen, de marge en de redenen; beheerders
kunnen daar per kwartier een keuze vastzetten.

## Diagnose

Download diagnosegegevens via het menu van de integratie onder **Instellingen → Apparaten en
diensten**. Het meldingsdoel en de locatie worden weggelaten. Het tabblad Diagnose op de kaart toont
dezelfde informatie live.

## Versies en licentie

Versies volgen **JAAR.MAAND.RELEASENUMMER**, bijvoorbeeld `2026.12.02`: het laatste getal is het
volgnummer binnen de maand, niet de dag. De code en het eigen icoon vallen onder de
[MIT-licentie](LICENSE). Dit is een onafhankelijke community-integratie, geen officieel product van
Victron Energy of Home Assistant.

Verwijderen: verwijder de integratie in **Apparaten en diensten** (het normale netsetpoint wordt
teruggezet als de integratie aan het regelen was), verwijder hem via HACS en herstart Home Assistant.
