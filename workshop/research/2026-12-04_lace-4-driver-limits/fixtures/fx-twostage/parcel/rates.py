"""Per-zone shipping rates, quoted in integer cents."""
from parcel.weights import billable_kilograms

ZONE_RATES = {"A": 495, "B": 905, "C": 1250}  # cents per billable kilogram
EXPRESS_MULTIPLIER = 2


def zone_rate(zone: str) -> int:
    try:
        return ZONE_RATES[zone]
    except KeyError:
        raise ValueError(f"unknown zone: {zone!r}") from None


def quote(grams: int, zone: str, express: bool = False) -> int:
    """Shipping cost in cents for one parcel."""
    cents = billable_kilograms(grams) * zone_rate(zone)
    if express:
        cents *= EXPRESS_MULTIPLIER
    return cents


def cheapest_zone(grams: int, zones=None) -> str:
    """The zone with the lowest standard quote for this weight."""
    candidates = list(zones) if zones is not None else sorted(ZONE_RATES)
    if not candidates:
        raise ValueError("no zones to choose from")
    return min(candidates, key=lambda z: (quote(grams, z), z))


def quote_table(grams: int) -> dict:
    """Standard quote in every known zone, keyed by zone name."""
    return {zone: quote(grams, zone) for zone in sorted(ZONE_RATES)}
