import pytest

from shop.stock import reserve_all


def test_success_still_reserves():
    stock = {"a": 5, "b": 2}
    reserve_all(stock, [("a", 2), ("b", 2)])
    assert stock == {"a": 3, "b": 0}


def test_failure_reserves_nothing():
    stock = {"a": 5, "b": 2, "c": 0}
    with pytest.raises(ValueError):
        reserve_all(stock, [("a", 2), ("b", 1), ("c", 1)])
    assert stock == {"a": 5, "b": 2, "c": 0}
