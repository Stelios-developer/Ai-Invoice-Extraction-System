"""Money / amount utilities — robust to mixed currency formats."""
from __future__ import annotations

import re
from typing import Optional

# Currency symbols/codes we strip when parsing
_CURRENCY_TOKENS = re.compile(
    r"(?i)(eur|usd|gbp|chf|jpy|€|\$|£|¥)"
)
_NON_NUMERIC = re.compile(r"[^0-9,.\-]")


def clean_amount(value: object) -> Optional[float]:
    """Normalize a string-or-number into a float amount.

    Handles:
    - thousands separators in either US (1,234.56) or EU (1.234,56) style
    - currency symbols (€, $, £, EUR, USD)
    - parentheses for negatives, e.g. "(123.45)" -> -123.45
    - whitespace and stray characters
    Returns None for empty / unparseable values.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (value != value):  # NaN
            return None
        return float(value)

    s = str(value).strip()
    if not s:
        return None

    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]

    s = _CURRENCY_TOKENS.sub("", s)
    s = _NON_NUMERIC.sub("", s).strip()

    if not s:
        return None

    # Decide the decimal separator.
    if "," in s and "." in s:
        # The right-most separator is the decimal one.
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        # Could be 1,234 (thousands) or 12,34 (decimal). If exactly one comma
        # followed by 1-2 digits, treat as decimal.
        if re.match(r"^-?\d{1,3},\d{1,2}$", s):
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")

    try:
        amount = float(s)
    except ValueError:
        return None
    return -amount if negative else amount


def detect_currency(text: str) -> Optional[str]:
    """Best-effort currency detection from raw text."""
    if not text:
        return None
    t = text.upper()
    if "EUR" in t or "€" in text:
        return "EUR"
    if "USD" in t or "$" in text:
        return "USD"
    if "GBP" in t or "£" in text:
        return "GBP"
    if "CHF" in t:
        return "CHF"
    return None


def round_money(value: Optional[float], digits: int = 2) -> Optional[float]:
    if value is None:
        return None
    return round(float(value), digits)


def amounts_match(a: Optional[float], b: Optional[float], tolerance: float = 0.01) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= tolerance
