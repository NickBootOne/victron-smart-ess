"""Generate provider test fixtures in the exact attribute formats of the source integrations.

Zonneplan ONE (2026.12): forecast items with amounts scaled by 1e7, plus epex_price and
return_price in EUR/kWh. EPEX Spot (mampfes/ha-epex-spot): data items with price_per_kwh.
Prices are synthetic but follow realistic Dutch levels. Run: python scripts/make_fixtures.py
"""

import datetime as dt
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
AMS = ZoneInfo("Europe/Amsterdam")
UTC = dt.UTC


def main() -> None:
    start = dt.datetime(2026, 12, 9, 0, 0, tzinfo=AMS).astimezone(UTC)
    items = []
    for q in range(192):  # today + tomorrow
        s = start + dt.timedelta(minutes=15 * q)
        e = s + dt.timedelta(minutes=15)
        hour = (q // 4) % 24
        epex = 0.085 + 0.06 * math.sin((hour - 6) / 24 * 2 * math.pi)
        epex += 0.05 if 17 <= hour < 20 else 0
        epex -= 0.12 if q in (13, 14) else 0
        epex = round(epex, 5)
        excl = (epex + 0.02) * 1.21  # incl. VAT and markup, excl. energy tax
        incl = excl + 0.1108  # + energy tax incl. VAT (illustrative)
        ret = (excl - 0.02) / 1.21 + 0.02
        items.append(
            {
                "start_date": s.isoformat(),
                "end_date": e.isoformat(),
                "price_tax_included": {"amount": round(incl * 1e7)},
                "price_tax_excluded": {"amount": round(excl * 1e7)},
                "sustainability_score": {"permille": 400},
                "epex_price": epex,
                "return_price": round(ret, 6),
                "bonus_active": False,
            }
        )
    state = items[0]["price_tax_included"]["amount"] / 1e7
    (OUT / "zonneplan_quarter_hourly.json").write_text(
        json.dumps(
            {
                "state": f"{state:.4f}",
                "attributes": {"forecast": items, "unit_of_measurement": "€/kWh"},
            },
            indent=1,
        )
    )
    legacy = [
        {k: v for k, v in it.items() if k not in ("epex_price", "return_price", "bonus_active")}
        for it in items[:8]
    ]
    (OUT / "zonneplan_legacy_items.json").write_text(
        json.dumps({"state": "0.30", "attributes": {"forecast": legacy}}, indent=1)
    )
    data = [
        {
            "start_time": it["start_date"],
            "end_time": it["end_date"],
            "price_per_kwh": it["epex_price"],
        }
        for it in items[:96]
    ]
    (OUT / "epex_spot.json").write_text(
        json.dumps(
            {
                "state": str(data[0]["price_per_kwh"]),
                "attributes": {"data": data, "unit_of_measurement": "EUR/kWh"},
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
