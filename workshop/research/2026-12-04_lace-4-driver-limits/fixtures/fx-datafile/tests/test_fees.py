import copy
from decimal import Decimal

import pytest

from ledger import fees
from ledger.fees import fee_for


def check(amount: str, tier: str, expected: str) -> None:
    got = fee_for(amount, tier)
    assert got == Decimal(expected), f"{tier} fee on {amount} should be {expected}, got {got}"


def test_basic_tier_rate_on_round_amount():
    check("200.00", "basic", "3.00")


def test_basic_tier_rounds_half_up_to_cents():
    check("1001.00", "basic", "15.02")


def test_standard_tier_rate_on_round_amount():
    check("1000.00", "standard", "7.50")


def test_standard_tier_rate_above_minimum():
    check("400.00", "standard", "3.00")


def test_standard_tier_minimum_applies_to_small_amounts():
    check("10.00", "standard", "2.50")


def test_standard_tier_rate_on_amount_outside_the_usual_set():
    check("1001.00", "standard", "7.51")


def test_standard_tier_rate_is_read_from_the_schedule(monkeypatch):
    schedule = copy.deepcopy(fees.load_schedule())
    schedule["tiers"]["standard"]["rate_bp"] = 200
    monkeypatch.setattr(fees, "load_schedule", lambda: schedule)
    assert fee_for("1001.00", "standard") == Decimal("20.02")


def test_premium_tier_rate_on_round_amount():
    check("2000.00", "premium", "8.00")


def test_unknown_tier_is_rejected():
    with pytest.raises(KeyError):
        fee_for("100.00", "platinum")
