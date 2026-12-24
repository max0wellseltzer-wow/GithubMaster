"""Exchange rate lookup, in parts per million of the quote currency per unit of the base."""

ONE = 1_000_000


def rate_ppm(table, base, quote, day):
    """Return the ppm rate for base -> quote as of an ISO date string."""
    if base == quote:
        return ONE
    entries = table.get((base, quote), [])
    dated = [(eff, ppm) for eff, ppm in entries if eff < day]
    if not dated:
        raise LookupError(f"no {base}/{quote} rate for {day}")
    return max(dated)[1]
