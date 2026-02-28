"""
backend/app/utils/helpers.py
"""

from datetime import datetime
import re

DATE_FORMATS = [
    "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y", "%d/%b/%Y",
    "%d-%m-%y", "%d/%m/%y", "%Y-%m-%d",
    "%d %b %Y", "%d-%b-%y",
]

DATE_RE = re.compile(r"\d{2}[-/]\d{2}[-/]\d{2,4}")


def parse_date(value: str) -> str:
    value = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return value


def clean_amount(value) -> float:
    val = str(value).strip().replace(",", "").replace(" ", "")
    if val in ("", "-", "None", "nan", "N/A"):
        return 0.0
    try:
        return float(val)
    except ValueError:
        return 0.0


def is_date_row(row: list) -> bool:
    if not row:
        return False
    return bool(DATE_RE.match(str(row[0]).strip()))


def is_header_row(row: list, keywords: list) -> bool:
    first = str(row[0]).strip().lower() if row else ""
    return first in keywords
