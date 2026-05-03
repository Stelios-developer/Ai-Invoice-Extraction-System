"""Date parsing utilities, tolerant of common invoice date formats."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional


_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%m-%d-%Y",
    "%m/%d/%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%Y%m%d",
)


def parse_date(value: object) -> Optional[date]:
    """Parse a value into a `date` using a list of common formats.

    Returns None for empty / unparseable values; never raises.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    if not s or s.lower() in {"nan", "none", "null"}:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # ISO-ish fallback
    try:
        return datetime.fromisoformat(s).date()
    except ValueError:
        return None


def to_iso(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None
