"""Tax rules by region."""
from .money import round_cents
RATES = {"CA": 0.0725, "NY": 0.04, "TX": 0.0625, "OR": 0.0}
def tax_for(region, subtotal):
    rate = RATES.get(region, 0.05)
    return round_cents(subtotal * rate)
