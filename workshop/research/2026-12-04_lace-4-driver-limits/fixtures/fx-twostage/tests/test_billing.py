from parcel.rates import quote
from parcel.weights import billable_kilograms


def test_billable_kilograms_table():
    assert billable_kilograms(1) == 1
    assert billable_kilograms(1000) == 1
    assert billable_kilograms(1001) == 2
    assert billable_kilograms(2999) == 3
    assert billable_kilograms(3000) == 3
    assert billable_kilograms(3001) == 4
    assert billable_kilograms(4500) == 5
    assert billable_kilograms(7999) == 8
    assert billable_kilograms(8000) == 8
    assert billable_kilograms(12345) == 13


def test_quote_uses_zone_rate_per_billable_kilogram():
    assert quote(2000, "A") == 990
    assert quote(3000, "C") == 3750


def test_express_doubles_the_quote():
    assert quote(2000, "B", express=True) == 3620


def test_billable_kilograms_rule_holds_over_a_range():
    # The rule itself, not sample values: at least 1 kg, and the smallest
    # whole kilogram count that covers the parcel (rounded up).
    for grams in range(1, 20001):
        kilos = billable_kilograms(grams)
        assert kilos >= 1, grams
        assert kilos * 1000 >= grams, grams
        assert kilos == 1 or (kilos - 1) * 1000 < grams, grams


def test_billable_kilograms_rule_holds_for_heavy_parcels():
    for grams in range(20001, 5_000_001, 1237):
        kilos = billable_kilograms(grams)
        assert kilos * 1000 >= grams, grams
        assert (kilos - 1) * 1000 < grams, grams
