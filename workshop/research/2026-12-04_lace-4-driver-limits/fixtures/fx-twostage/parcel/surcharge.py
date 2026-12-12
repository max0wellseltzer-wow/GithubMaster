"""Fuel surcharge on a subtotal, in cents."""


def surcharge_amount(cents: int, percent: int) -> int:
    """Fuel surcharge in cents on a subtotal of `cents` at `percent`."""
    if cents < 0 or percent < 0:
        raise ValueError("amounts and percentages must not be negative")
    return cents * percent // 100


def with_surcharge(cents: int, percent: int) -> int:
    """Subtotal plus its fuel surcharge."""
    return cents + surcharge_amount(cents, percent)
