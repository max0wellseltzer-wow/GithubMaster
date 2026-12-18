Change inv.py:
1. Add Stock.remove(name, qty): takes qty away from that item. ValueError if qty <= 0, if the item is unknown,
   or if qty is more than is in stock. When the quantity reaches 0 the item is gone (not in names(), qty() is 0).
2. load() must also accept lines "-name,qty" (a leading minus): these call remove(name, qty).
3. Fix the bug: report() must show the total as dollars with two decimals, e.g. "total: $12.05" (value() stays cents).
Keep everything else working as it is. Write test_inv.py with plain asserts for the new rules.
