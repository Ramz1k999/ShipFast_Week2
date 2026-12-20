"""T10: the pipeline.

    python -m shipfast.main --data data --out out --api-url http://localhost:8000 --api-key dev-key [--dsn ...]
"""
from __future__ import annotations

import argparse
import sys
import json
import pathlib

import pandas as pd

from .api import ApiClient
from .cleaning import clean_shipments, load_reference, read_shipments
from .events import delivery_metrics, read_events
from .load import load_shipments
from .report import carrier_report


def fmt(value, digits):
    return "" if pd.isna(value) else f"{value:.{digits}f}"


def save(df, path, digits):
    df = df.copy()
    for col, d in digits.items():
        df[col] = [fmt(v, d) for v in df[col]]
    df.to_csv(path, index=False, encoding="utf-8", date_format="%Y-%m-%d %H:%M:%S")

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--api-url", required=True)
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--dsn", help="optional: also load the clean shipments into PostgreSQL")
    a = ap.parse_args(argv)
    data = pathlib.Path(a.data)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    # считаем
    carriers, cities = load_reference(data)
    raw = read_shipments(data / "shipments.csv")
    clean, rejects = clean_shipments(raw, carriers, cities)
    events, stats = read_events(data / "events")
    metrics = delivery_metrics(clean, events)
    api = ApiClient(a.api_url, a.api_key)
    report = carrier_report(clean, metrics, carriers, api.get_rate)
    customers = api.get_all_customers()
    if a.dsn:
        load_shipments(clean, a.dsn)

    # сохраняем таблицы
    save(clean, out / "clean_shipments.csv", {"weight_kg": 3, "cost": 2})
    save(rejects, out / "rejects.csv", {})
    save(report, out / "carrier_report.csv", {"on_time_rate": 4, "avg_transit_hours": 2, "revenue_usd": 2})
    metrics["on_time"] = ["" if v is None else str(v).lower() for v in metrics["on_time"]]
    save(metrics, out / "delivery_metrics.csv", {"transit_hours": 2})

    # сводка
    summary = {
        "rows_read": len(raw),
        "clean": len(clean),                  
        "rejected": len(rejects),
        "rejects_by_reason": {k: int(v) for k, v in rejects["reason"].value_counts().items()},
        "events": stats,
        "customers": len(customers)
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
