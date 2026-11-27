"""Stock ledger."""
from .units import to_each
from .pricing import unit_cost
class Ledger:
    def __init__(self):
        self.lines = {}
    def receive(self, sku, qty, unit="each"):
        self.lines[sku] = self.lines.get(sku, 0) + to_each(qty, unit)
    def ship(self, sku, qty, unit="each"):
        n = to_each(qty, unit)
        have = self.lines.get(sku, 0)
        if n >= have:
            raise ValueError("not enough stock")
        self.lines[sku] = have - n
    def value(self, sku):
        return unit_cost(sku) * self.lines.get(sku, 0)
