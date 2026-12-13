"""Fee calculation for payment amounts, by fee tier.

Tier terms are looked up on first use and cached for the life of the process.
"""
from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

SCHEDULE_SOURCE = Path(__file__).resolve().parent / "data" / "fees.json"
CENT = Decimal("0.01")
BASIS_POINTS = Decimal("10000")


@lru_cache(maxsize=1)
def load_schedule() -> dict:
    with SCHEDULE_SOURCE.open(encoding="utf-8") as fh:
        return json.load(fh)


def fee_for(amount: Decimal | str, tier: str) -> Decimal:
    """Return the fee on `amount` for `tier`, rounded half-up to cents and never below the tier minimum."""
    value = Decimal(amount)
    if value < 0:
        raise ValueError("amount must not be negative")
    spec = load_schedule()["tiers"].get(tier)
    if spec is None:
        raise KeyError(f"unknown fee tier: {tier!r}")
    raw = value * Decimal(spec["rate_bp"]) / BASIS_POINTS
    fee = raw.quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, Decimal(spec["minimum"]))
