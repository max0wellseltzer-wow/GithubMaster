"""Unit conversion."""
FACTORS = {"each": 1, "dozen": 12, "case": 24}
def to_each(qty, unit):
    return qty * FACTORS[unit]
