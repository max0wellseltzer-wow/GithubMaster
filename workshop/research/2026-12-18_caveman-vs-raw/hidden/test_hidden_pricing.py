from shop.pricing import apply_coupon, cart_total


def test_percent_values():
    assert apply_coupon(1000, {"kind": "percent", "value": 10}) == 900
    assert apply_coupon(2000, {"kind": "percent", "value": 50}) == 1000
    assert apply_coupon(1000, {"kind": "percent", "value": 100}) == 0
    assert apply_coupon(1000, {"kind": "percent", "value": 0}) == 1000


def test_percent_is_whole_cents():
    got = apply_coupon(999, {"kind": "percent", "value": 15})
    assert isinstance(got, int) and got in (849, 850)


def test_flat_and_none_unchanged():
    assert apply_coupon(1000, {"kind": "flat", "value": 300}) == 700
    assert apply_coupon(200, {"kind": "flat", "value": 300}) == 0
    assert cart_total([(250, 4)]) == 1000
