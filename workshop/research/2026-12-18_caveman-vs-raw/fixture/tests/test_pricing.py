from shop.pricing import cart_total, line_total


def test_line_total():
    assert line_total(250, 4) == 1000


def test_percent_coupon():
    assert cart_total([(250, 4)], {"kind": "percent", "value": 10}) == 900


def test_flat_coupon():
    assert cart_total([(250, 4)], {"kind": "flat", "value": 300}) == 700
