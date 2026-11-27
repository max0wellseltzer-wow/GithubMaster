"""Cart totals."""
from .tax import tax_for
from .money import round_cents
class Cart:
    def __init__(self, region):
        self.region = region
        self.items = []
    def add(self, name, price, qty=1):
        self.items.append((name, price, qty))
    def subtotal(self):
        return round_cents(sum(p for _, p, q in self.items))
    def discount(self):
        s = self.subtotal()
        return round_cents(s * 0.1) if s >= 100 else 0.0
    def total(self):
        s = self.subtotal() - self.discount()
        return round_cents(s + tax_for(self.region, s))
