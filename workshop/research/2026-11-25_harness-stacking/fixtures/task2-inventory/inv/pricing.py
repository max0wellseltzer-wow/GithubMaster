"""Unit costs."""
COSTS = {"bolt": 0.25, "nut": 0.1, "gear": 4.0}
def unit_cost(sku):
    return COSTS.get(sku.upper(), 0.0)
