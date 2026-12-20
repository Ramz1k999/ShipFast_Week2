"""T8: carrier report."""
from __future__ import annotations

import pandas as pd

REPORT_COLUMNS = ["carrier_code", "carrier_name", "shipments", "delivered", "on_time_rate",
                  "avg_transit_hours", "revenue_usd"]


def carrier_report(clean: pd.DataFrame, metrics: pd.DataFrame, carriers: list[dict], get_rate) -> pd.DataFrame:
    """T8. One row per carrier in carriers.json, sorted by carrier_code. get_rate(date, currency) -> float."""
    df = clean.merge(metrics, on="shipment_id")
    df = df[df['status'] != 'cancelled']

    rows = []
    for c in sorted(carriers, key=lambda x: x["code"]):
        part = df[df["carrier_code"] == c["code"]]
        hours = part["transit_hours"].dropna()         
        on_time = part["on_time"].dropna()

        rate = None
        if len(on_time) > 0:
            rate = round(float(on_time.mean()), 4)

        avg = None
        if len(hours) > 0:
            avg = round(float(hours.mean()), 2)

        revenue = 0.0
        for day, currency, cost in zip(part["created_at"], part["currency"], part["cost"]):
            revenue += float(cost) / get_rate(day.date(), currency)               # C

        rows.append([c["code"], c["name"], len(part), len(hours), rate, avg, round(revenue, 2)])

    return pd.DataFrame(rows, columns=REPORT_COLUMNS, dtype=object)
