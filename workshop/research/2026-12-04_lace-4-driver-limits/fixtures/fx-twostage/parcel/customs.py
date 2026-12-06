"""Customs declarations: harmonised codes, declared values and a summary line."""
import re

HS_PATTERN = re.compile(r"^\d{6}(\d{2}(\d{2})?)?$")
CHAPTERS = {
    "09": "Coffee, tea, mate and spices",
    "19": "Preparations of cereals, flour, starch or milk",
    "42": "Articles of leather; travel goods",
    "61": "Articles of apparel, knitted or crocheted",
    "85": "Electrical machinery and equipment",
}
CURRENCY_FACTORS = {"EUR": 100, "USD": 100, "GBP": 100, "JPY": 1}


def normalise_hs(code: str) -> str:
    """Strip dots and spaces from a harmonised system code."""
    return re.sub(r"[.\s]", "", code)


def is_valid_hs(code: str) -> bool:
    """True for 6, 8 or 10 digit codes, with or without dots."""
    return bool(HS_PATTERN.match(normalise_hs(code)))


def chapter_of(code: str) -> str:
    """The first two digits of a valid code."""
    cleaned = normalise_hs(code)
    if not is_valid_hs(cleaned):
        raise ValueError(f"not a harmonised code: {code!r}")
    return cleaned[:2]


def chapter_name(code: str) -> str:
    """Description of the chapter, or a generic label for chapters not in the table."""
    return CHAPTERS.get(chapter_of(code), "Other goods")


def to_minor_units(amount: str, currency: str) -> int:
    """Convert a decimal string such as '12.50' to minor units (cents) for the currency."""
    if currency not in CURRENCY_FACTORS:
        raise ValueError(f"unsupported currency: {currency}")
    factor = CURRENCY_FACTORS[currency]
    whole, _, frac = amount.partition(".")
    if not whole.lstrip("-").isdigit() or (frac and not frac.isdigit()):
        raise ValueError(f"not a decimal amount: {amount!r}")
    digits = len(str(factor)) - 1
    frac = (frac + "0" * digits)[:digits]
    sign = -1 if whole.startswith("-") else 1
    return sign * (abs(int(whole)) * factor + int(frac or "0"))


def declaration_line(code: str, description: str, value_minor: int, currency: str) -> str:
    """One summary line for a declaration, e.g. '6109.10 | Shirts | 1250 USD'."""
    if not is_valid_hs(code):
        raise ValueError(f"not a harmonised code: {code!r}")
    cleaned = normalise_hs(code)
    head = cleaned[:4] + "." + cleaned[4:] if len(cleaned) > 4 else cleaned
    return f"{head} | {description.strip()} | {value_minor} {currency}"


def total_value(lines) -> dict:
    """Sum declared values per currency from (code, description, value, currency) tuples."""
    totals = {}
    for _code, _description, value, currency in lines:
        totals[currency] = totals.get(currency, 0) + value
    return dict(sorted(totals.items()))
