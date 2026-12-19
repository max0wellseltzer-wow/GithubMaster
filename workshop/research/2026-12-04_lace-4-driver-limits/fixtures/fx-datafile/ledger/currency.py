"""Money formatting for statements: rounding, grouping, symbols and negatives."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}
MINOR_UNITS = {"JPY": 0}
DEFAULT_MINOR = 2


def minor_units(code: str) -> int:
    return MINOR_UNITS.get(code.upper(), DEFAULT_MINOR)


def quantum(code: str) -> Decimal:
    return Decimal(1).scaleb(-minor_units(code))


def round_money(amount: Decimal, code: str) -> Decimal:
    return amount.quantize(quantum(code), rounding=ROUND_HALF_UP)


def group_digits(whole: str, sep: str = ",") -> str:
    sign = ""
    if whole.startswith("-"):
        sign, whole = "-", whole[1:]
    chunks = []
    while len(whole) > 3:
        chunks.append(whole[-3:])
        whole = whole[:-3]
    chunks.append(whole)
    return sign + sep.join(reversed(chunks))


def format_money(amount: Decimal, code: str = "USD", *, parens: bool = False) -> str:
    code = code.upper()
    signed = round_money(amount, code)
    text = f"{abs(signed):.{minor_units(code)}f}"
    whole, _, frac = text.partition(".")
    body = group_digits(whole)
    if frac:
        body += "." + frac
    symbol = SYMBOLS.get(code, code + " ")
    if signed < 0:
        return f"({symbol}{body})" if parens else f"-{symbol}{body}"
    return symbol + body


def parse_money(text: str) -> Decimal:
    cleaned = text.strip()
    for symbol in SYMBOLS.values():
        cleaned = cleaned.replace(symbol, "")
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    if negative:
        cleaned = cleaned[1:-1]
    value = Decimal(cleaned.replace(",", "").lstrip("-"))
    return -value if negative or text.strip().startswith("-") else value
