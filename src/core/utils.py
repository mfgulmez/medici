import re
from decimal import Decimal


def parse_turkish_number(val_str: str) -> Decimal:
    """Helper to convert Turkish number format (1.234,56) to Decimal.
    Also handles standard format (1234.56).
    """
    if not isinstance(val_str, str):
        return Decimal(str(val_str))

    val_str = val_str.strip()
    if not val_str:
        return Decimal("0")

    # Check if it has both dots and commas (e.g. 1.234,56)
    if "." in val_str and "," in val_str:
        first_dot = val_str.find(".")
        first_comma = val_str.find(",")
        if first_dot < first_comma:
            # 1.234,56 format
            val_str = val_str.replace(".", "").replace(",", ".")
        else:
            # 1,234.56 format (unlikely in TR but possible)
            val_str = val_str.replace(",", "")
    elif "," in val_str:
        # e.g. 1234,56
        val_str = val_str.replace(",", ".")
    else:
        # e.g. 1.234.567 (multiple dots without commas -> thousand separators)
        if val_str.count(".") > 1:
            val_str = val_str.replace(".", "")
        elif val_str.count(".") == 1:
            # In Turkish format without comma, a single dot followed by '000' (e.g. 1.000 or 10.000)
            # is a thousand separator. Standard decimals like 1.234 or 1.234567 are preserved.
            clean_str = re.sub(r"[^\d.-]", "", val_str)
            parts = clean_str.split(".")
            if len(parts) == 2 and parts[1] == "000":
                val_str = clean_str.replace(".", "")

    # Remove any remaining non-numeric chars except dot and minus
    val_str = re.sub(r"[^\d.-]", "", val_str)

    if not val_str or val_str == "-" or val_str == ".":
        return Decimal("0")

    try:
        return Decimal(val_str)
    except Exception:
        return Decimal("0")


def normalize_rate(value: float | Decimal) -> Decimal:
    """Normalizes percentage rates (e.g., 32.5 or 0.325) to a standard decimal representation (0.325)."""
    val = Decimal(str(value))
    if val > Decimal("1.0"):
        return val / Decimal("100.0")
    return val


NUMERIC_PATTERN = re.compile(r"^-?\d+(\.\d+)?([eE][-+]?\d+)?$")


def sanitize_csv_cell(val: object) -> object:
    """Escapes leading formula trigger characters (=, +, @, tab, CR, or - followed by non-numeric syntax)
    to prevent CSV formula injection (CWE-1236) while strictly preserving valid numeric data.
    """
    if val is None:
        return ""

    if isinstance(val, (int, float, Decimal)):
        return val

    val_str = str(val)
    if not val_str:
        return ""

    # Escape dangerous formula triggers (including raw tab / CR)
    if val_str.startswith(("\t", "\r", "=", "+", "@")):
        return f"'{val_str}"

    stripped = val_str.strip()
    if not stripped:
        return ""

    # Pure numeric strings (e.g. "-1002.42", "0.00", "123") are safe numbers and must not be escaped
    if NUMERIC_PATTERN.match(stripped):
        return stripped

    if stripped.startswith("-"):
        # If starts with '-' but is not purely numeric (e.g. -SUM(A1:B1)), escape it
        rest = stripped[1:].strip()
        if not NUMERIC_PATTERN.match(rest):
            return f"'{stripped}"

    return stripped

