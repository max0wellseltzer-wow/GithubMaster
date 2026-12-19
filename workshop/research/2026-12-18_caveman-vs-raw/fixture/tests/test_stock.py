from shop.stock import reserve_all


def test_reserve_all():
    stock = {"a": 5, "b": 2}
    reserve_all(stock, [("a", 2), ("b", 2)])
    assert stock == {"a": 3, "b": 0}
