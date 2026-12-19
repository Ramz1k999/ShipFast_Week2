"""T1–T3: parsing helpers. Rules: TASKS.md and DATASET.md."""
from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal

TASHKENT = dt.timezone(dt.timedelta(hours=5))

def parse_amount(value) -> Decimal | None:
    """T1. A money string (or int/Decimal) -> Decimal with exactly 2 decimals, None if empty, ValueError if invalid."""
    if value is None:
        return None

    if isinstance(value, (int, Decimal)):
        result = Decimal(value).quantize(Decimal("0.01"))
        if result != value:
            raise ValueError(f"bad amount: {value!r}")
        return result

    text = str(value).strip().lower()
    if text in {"", "-", "n/a", "na", "null", "none"}:
        return None

    for token in ["$", "so'm", "som", "uzs", "usd", "kzt", "\u00a0", "\u202f", "\u2009", " ", "\t"]:
        text = text.replace(token, "")

    negative = text.startswith("-")
    if negative:
        text = text[1:]


    patterns = [
        r"[0-9]+",                                
        r"[0-9]+[.,][0-9]{1,2}",                  
        r"[0-9]{1,3}(,[0-9]{3})+(\.[0-9]{1,2})?", 
        r"[0-9]{1,3}(\.[0-9]{3})+(,[0-9]{1,2})?"  
    ]
    if not any(re.fullmatch(p, text) for p in patterns):
        raise ValueError(f"bad amount: {value!r}")


    if "." in text and "," in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")

    elif "," in text or "." in text:
        sep = "," if "," in text else "."
        parts = text.split(sep)
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            text = text.replace(sep, ".")
        else:
            text = text.replace(sep, "")

    result = Decimal(text).quantize(Decimal("0.01"))
    if negative:
        result = -result
    return result



def parse_datetime(value) -> dt.datetime | None:
    """T2. Any supported timestamp -> NAIVE datetime in Tashkent local time (UTC+5). None if empty."""
    if value is None:
                return None
    
    text = str(value).strip()
    
    if text == "":
        return None

    if re.fullmatch(r"[0-9]{9,11}", text):
        return dt.datetime(1970, 1, 1, 5) + dt.timedelta(seconds=int(text))

    for fmt in [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M"
    ]:
        for zone in ["", "%z"]:
            try:
                result = dt.datetime.strptime(text, fmt + zone)
            except ValueError:
                continue                  # не подошёл, берём следующий
            if result.tzinfo is not None:
                result = result.astimezone(TASHKENT).replace(tzinfo=None)
            return result

    raise ValueError(f"bad datetime: {value!r}")

def parse_date(value) -> dt.date | None:
    """T2. YYYY-MM-DD, DD.MM.YYYY or MM/DD/YYYY -> date. None if empty."""
    if value is None:
        return None

    text = str(value).strip()

    if text == "":
        return None

    for fmt in ["%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y"]:
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            pass

    raise ValueError(f"bad date: {value!r}")

def parse_weight(value) -> float | None:
    """T3. '1.5', '1,5', '2.25 kg', '1500g' -> kilograms rounded to 3 decimals. None if empty."""
    if value is None:
        return None

    text = str(value).strip().lower()

    if text == "":
        return None

    match = re.fullmatch(r"(-?[0-9]+(?:[.,][0-9]+)?)\s*(kg|g)?", text)
    if match is None:
        raise ValueError(f"bad weight: {value!r}")

    number = float(match.group(1).replace(",", "."))
    unit = match.group(2) 

    if unit == 'g':
        number = number / 1000

    return round(number, 3)

def normalize_phone(value) -> str | None:
    """T3. Any Uzbek phone spelling -> '+998XXXXXXXXX', or None if it isn't a valid Uzbek number."""
    if value is None:
        return None
    digits = re.sub(r"[^0-9]", "", str(value))

    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    if len(digits) == 9:
        return "+998" + digits
    if len(digits) == 10 and digits.startswith("8"):
        return "+998" + digits[-9:]

    return None
