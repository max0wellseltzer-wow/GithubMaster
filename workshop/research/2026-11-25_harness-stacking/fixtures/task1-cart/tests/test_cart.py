from shop.cart import Cart
def test_qty_counts():
    c = Cart("OR"); c.add("pen", 2.5, qty=4)
    assert c.subtotal() == 10.0
def test_discount_and_tax():
    c = Cart("CA"); c.add("chair", 60, qty=2)
    assert c.discount() == 12.0
    assert c.total() == 115.83
def test_unknown_region():
    c = Cart("ZZ"); c.add("x", 10)
    assert c.total() == 10.5
