"""Manifest totals: parcel quotes plus one fuel surcharge on the subtotal."""
from parcel.rates import quote
from parcel.surcharge import surcharge_amount


def manifest_total(parcels, fuel_percent: int = 0) -> int:
    """Total in cents for parcels given as (grams, zone, express) tuples."""
    subtotal = sum(quote(grams, zone, express) for grams, zone, express in parcels)
    return subtotal + surcharge_amount(subtotal, fuel_percent)


def line_items(parcels) -> list:
    """One (index, cents) pair per parcel, in manifest order."""
    return [(i, quote(grams, zone, express)) for i, (grams, zone, express) in enumerate(parcels)]
