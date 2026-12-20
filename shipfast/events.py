"""T5–T6: tracking events and delivery metrics."""
from __future__ import annotations

import pandas as pd
import json
import pathlib

from .parsing import parse_datetime

def parse_line(line):
    try:
        obj = json.loads(line)
        ts = parse_datetime(obj["ts"])
    except (ValueError, KeyError, TypeError):
        return None
    if ts is None or not obj.get("event_id") or not obj.get("shipment_id") or not obj.get("type"):
        return None
    return {"event_id": obj["event_id"], "shipment_id": obj["shipment_id"], "type": obj["type"], "ts": ts}

def read_events(folder) -> tuple[pd.DataFrame, dict]:
    """T5. Read every *.jsonl file in folder -> (events DataFrame, stats dict)."""
    files = sorted(pathlib.Path(folder).glob("*.jsonl"))

    # все непустые строки из всех файлов
    lines = []
    for path in files:
        lines += path.read_text(encoding="utf-8").split("\n")
    lines = [x for x in lines if x.strip() != ""]

    # разбираем каждую строку, плохие становятся None
    parsed = [parse_line(x) for x in lines]
    good = [e for e in parsed if e is not None]

    # дальше pandas
    df = pd.DataFrame(good, columns=["event_id", "shipment_id", "type", "ts"])
    unique = df.drop_duplicates("event_id", keep="first")

    stats = {
        "files": len(files),
        "lines": len(lines),
        "bad_lines": len(lines) - len(good),
        "duplicates": len(df) - len(unique),
        "events": len(unique),
    }
    return unique.sort_values(["ts", "event_id"], ignore_index=True), stats


def delivery_metrics(clean: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """T6. One row per clean shipment: shipment_id, delivered_at, transit_hours, on_time."""
    raise NotImplementedError
