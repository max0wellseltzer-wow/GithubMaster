import pytest

from shop.stock import reserve_all


def test_same_sku_twice_over_stock_reserves_nothing():
    stock = {"a": 3}
    with pytest.raises(ValueError):
        reserve_all(stock, [("a", 2), ("a", 2)])
    assert stock == {"a": 3}
