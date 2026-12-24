"""Integer minor-unit conversion between currencies, rounding half up away from zero."""
from ledger.rates import rate_ppm

PPM = 1_000_000


def convert_minor(minor, src, dst, day, table):
    """Convert minor units of src into dst using the rate for day."""
    ppm = rate_ppm(table, src, dst, day)
    whole, rest = divmod(abs(minor) * ppm, PPM)
    if 2 * rest >= PPM:
        whole += 1
    return whole if minor >= 0 else -whole
