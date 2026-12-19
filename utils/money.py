"""Currency formatting. Omani rial (OMR) is conventionally shown with 3
decimal places; other currencies default to 2."""

_DECIMALS = {"OMR": 3, "KWD": 3, "BHD": 3}


def format_price(amount, currency="OMR"):
    """Return e.g. "OMR 2.500". Accepts numeric or numeric-string amounts."""
    decimals = _DECIMALS.get(currency.upper(), 2)
    value = float(amount)
    return f"{currency} {value:.{decimals}f}"
