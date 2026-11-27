import pytest
from inv.stock import Ledger
def test_ship_all():
    l = Ledger(); l.receive("bolt", 1, "dozen"); l.ship("bolt", 12)
    assert l.lines["bolt"] == 0
def test_ship_too_much():
    l = Ledger(); l.receive("nut", 5)
    with pytest.raises(ValueError):
        l.ship("nut", 6)
def test_value():
    l = Ledger(); l.receive("gear", 2, "case")
    assert l.value("gear") == 192.0
