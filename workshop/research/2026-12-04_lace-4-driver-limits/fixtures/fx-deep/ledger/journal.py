"""Parse journal text into entry dicts. One entry per line: DAY ACCOUNT CCY AMOUNT [NOTE...]."""
import re

LINE = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+(\S+)\s+([A-Z]{3})\s+(-?\d+(?:\.\d{1,2})?)(?:\s+(.*))?$")
EXPONENT = {"EUR": 2, "USD": 2, "GBP": 2, "JPY": 0}


class JournalError(ValueError):
    """A journal line that does not match the expected shape."""


def to_minor(text, ccy):
    """Turn an amount string such as '-12.5' into integer minor units for the currency."""
    exponent = EXPONENT.get(ccy, 2)
    sign = -1 if text.startswith("-") else 1
    whole, _, frac = text.lstrip("-").partition(".")
    if len(frac) > exponent:
        raise JournalError(f"too many decimal places for {ccy}: {text}")
    return sign * int(whole + frac.ljust(exponent, "0"))


def parse_line(line):
    """Return one entry dict for a journal line, or raise JournalError."""
    match = LINE.match(line.strip())
    if not match:
        raise JournalError(f"cannot parse: {line!r}")
    day, account, ccy, amount, note = match.groups()
    return {
        "day": day,
        "account": account,
        "ccy": ccy,
        "minor": to_minor(amount, ccy),
        "note": note or "",
    }


def parse_text(text):
    """Parse every non-blank line that is not a comment; comments start with #."""
    entries = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            entries.append(parse_line(line))
        except JournalError as exc:
            raise JournalError(f"line {number}: {exc}") from exc
    return entries


def sort_entries(entries):
    """Order entries by day, then account; Python's sort keeps file order for exact ties."""
    return sorted(entries, key=lambda e: (e["day"], e["account"]))


def totals_by_currency(entries):
    """Sum minor units per currency, with no conversion."""
    out = {}
    for entry in entries:
        out[entry["ccy"]] = out.get(entry["ccy"], 0) + entry["minor"]
    return out


def accounts_seen(entries):
    """Sorted list of the distinct account names in the entries."""
    return sorted({entry["account"] for entry in entries})


def notes_for(entries, account):
    """Non-empty notes attached to one account, in file order."""
    return [e["note"] for e in entries if e["account"] == account and e["note"]]
