"""T4: shipment cleaning."""
from __future__ import annotations

import json
import pathlib

import pandas as pd

from .parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight  # noqa: F401


CLEAN_COLUMNS = ["shipment_id", "customer_phone", "carrier_code", "origin_city", "dest_city", "created_at",
                 "promised_date", "weight_kg", "cost", "currency", "status", "updated_at"]


def load_reference(data_dir) -> tuple[list[dict], dict]:
    """Given: returns (carriers, cities) from carriers.json and cities.json."""
    d = pathlib.Path(data_dir)
    carriers = json.loads((d / "carriers.json").read_text(encoding="utf-8"))["carriers"]
    cities = json.loads((d / "cities.json").read_text(encoding="utf-8"))
    return carriers, cities


def read_shipments(path) -> pd.DataFrame:
    """Given: every column as a string, empty cells as "" (not NaN)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def clean_shipments(raw: pd.DataFrame, carriers: list[dict], cities: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """T4. Returns (clean, rejects). See TASKS.md for the exact rules, columns and order."""
    rejects = []
    latest = {}

    for n, row in enumerate(raw.to_dict("records"), start=1):
        sid = row["shipment_id"].strip()

        if sid == "":
            rejects.append({"row": n, "shipment_id": "", "reason": "MISSING_ID"})
            continue

        updated = parse_datetime(row["updated_at"])
        if sid not in latest or updated >= latest[sid][0]:
            latest[sid] = (updated, n, row)

    clean = []

    carrier_codes = {c["code"] for c in carriers}

    city_names = {}
    for name, aliases in cities.items():
        for alias in [name] + aliases:
            city_names[alias.strip().casefold()] = name

    for sid, (updated, n, row) in latest.items():
        # дата
        try:
            created = parse_datetime(row["created_at"])
            promised = parse_date(row["promised_date"])
        except ValueError:
            created = None
        if created is None:
            rejects.append({"row": n, "shipment_id": sid, "reason": "BAD_DATE"})
            continue

        # вес
        try:
            weight = parse_weight(row["weight_kg"])
        except ValueError:
            weight = None
        if weight is None or weight <= 0:
            rejects.append({"row": n, "shipment_id": sid, "reason": "BAD_WEIGHT"})
            continue


        try:
            cost = parse_amount(row["cost"])

        except ValueError:
            cost = None
        if cost is None or cost <= 0:
            rejects.append({"row": n, "shipment_id": sid, "reason": "BAD_COST"})
            continue


        carrier = row["carrier_code"].strip().upper()
        if carrier not in carrier_codes:
            rejects.append({"row": n, "shipment_id": sid, "reason": "UNKNOWN_CARRIER"})
            continue

        origin = city_names.get(row["origin_city"].strip().casefold())
        dest = city_names.get(row["dest_city"].strip().casefold())

        if origin is None or dest is None:
            rejects.append({"row": n, "shipment_id": sid, "reason": "UNKNOWN_CITY"})
            continue


        status = row["status"].strip().lower().replace("-", "_").replace(" ", "_")
        if status == "canceled":
            status = "cancelled"

        if status not in {"created", "in_transit", "delivered","cancelled", "lost"}:
            rejects.append({"row": n, "shipment_id": sid, "reason": "BAD_STATUS"})
            continue

        clean.append({
            "shipment_id": sid,
            "customer_phone": normalize_phone(row["customer_phone"]),
            "carrier_code": carrier,
            "origin_city": origin,
            "dest_city": dest,
            "created_at": created,
            "promised_date": promised,
            "weight_kg": weight,
            "cost": cost,
            "currency": row["currency"].strip().upper(),
            "status": status,
            "updated_at": updated,
        })

    clean.sort(key=lambda r: r["shipment_id"])
    rejects.sort(key=lambda r: r["row"])

    clean_df = pd.DataFrame(clean, columns=CLEAN_COLUMNS)
    clean_df["customer_phone"] = pd.Series([r["customer_phone"] for r in clean], dtype=object)

    rejects_df = pd.DataFrame(rejects, columns=["row", "shipment_id", "reason"])
    return clean_df, rejects_df
