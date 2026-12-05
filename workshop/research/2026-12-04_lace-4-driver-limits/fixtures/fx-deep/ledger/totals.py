"""Per-account totals in one base currency. Each entry is converted at the rate for its own day."""
from ledger.convert import convert_minor


def total_in(entries, base, on_day, table):
    """Sum entries dated on or before on_day, keyed by account, in base minor units."""
    totals = {}
    for entry in entries:
        if entry["day"] > on_day:
            continue
        value = convert_minor(entry["minor"], entry["ccy"], base, entry["day"], table)
        totals[entry["account"]] = totals.get(entry["account"], 0) + value
    return totals
