import math
from fractions import Fraction

from parcel.manifest import manifest_total
from parcel.surcharge import surcharge_amount


def test_manifest_total_without_surcharge_sums_quotes():
    parcels = [(1000, "A", False), (2000, "C", False), (3000, "B", True)]
    assert manifest_total(parcels, 0) == 8425


def test_surcharge_amount_table():
    assert surcharge_amount(1005, 10) == 101
    assert surcharge_amount(1013, 10) == 101
    assert surcharge_amount(1014, 10) == 101
    assert surcharge_amount(1015, 10) == 102
    assert surcharge_amount(1, 10) == 0
    assert surcharge_amount(25, 10) == 3
    assert surcharge_amount(1000, 15) == 150
    assert surcharge_amount(0, 10) == 0


def test_manifest_total_applies_surcharge_to_subtotal():
    parcels = [(1000, "A", False)]
    assert manifest_total(parcels, 10) == 545


def test_surcharge_amount_is_half_up_rounding_over_a_range():
    # Exact value cents * percent / 100 rounded half up to a whole cent.
    for cents in range(0, 2001):
        for percent in range(0, 101):
            exact = Fraction(cents * percent, 100)
            assert surcharge_amount(cents, percent) == math.floor(exact + Fraction(1, 2)), (cents, percent)


def test_surcharge_amount_is_half_up_rounding_for_large_subtotals():
    for cents in range(2001, 200_001, 1009):
        for percent in (7, 10, 15, 33, 99):
            exact = Fraction(cents * percent, 100)
            assert surcharge_amount(cents, percent) == math.floor(exact + Fraction(1, 2)), (cents, percent)
