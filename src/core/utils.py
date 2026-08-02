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
        return Decimal('0')
        
    # Check if it has both dots and commas (e.g. 1.234,56)
    if '.' in val_str and ',' in val_str:
        first_dot = val_str.find('.')
        first_comma = val_str.find(',')
        if first_dot < first_comma:
            # 1.234,56 format
            val_str = val_str.replace('.', '').replace(',', '.')
        else:
            # 1,234.56 format (unlikely in TR but possible)
            val_str = val_str.replace(',', '')
    elif ',' in val_str:
        # e.g. 1234,56
        val_str = val_str.replace(',', '.')
    else:
        # e.g. 1.234.567 or 1.234 (no commas)
        # If it exactly matches the thousand separator pattern (1-3 digits followed by groups of .ddd)
        if re.match(r'^\d{1,3}(?:\.\d{3})+$', val_str):
            val_str = val_str.replace('.', '')
        # else it might be a standard decimal like 1.23, keep the dot
        
    # Remove any remaining non-numeric chars except dot and minus
    val_str = re.sub(r'[^\d.-]', '', val_str)
    
    if not val_str or val_str == '-' or val_str == '.':
        return Decimal('0')
        
    try:
        return Decimal(val_str)
    except Exception:
        return Decimal('0')

def normalize_rate(value: float | Decimal) -> Decimal:
    """Normalizes percentage rates (e.g., 32.5 or 0.325) to a standard decimal representation (0.325)."""
    val = Decimal(str(value))
    if val > Decimal('1.0'):
        return val / Decimal('100.0')
    return val
