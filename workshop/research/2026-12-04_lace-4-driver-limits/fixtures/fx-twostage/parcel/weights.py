"""Parcel weights. Weights arrive in whole grams."""

MIN_BILLABLE_KG = 1


def check_grams(grams: int) -> int:
    if not isinstance(grams, int) or isinstance(grams, bool):
        raise TypeError("grams must be an integer")
    if grams < 1:
        raise ValueError("a parcel weighs at least one gram")
    return grams


def billable_kilograms(grams: int) -> int:
    """Whole kilograms a parcel is charged for."""
    grams = check_grams(grams)
    kilos = grams // 1000
    return max(MIN_BILLABLE_KG, kilos)


def total_grams(weights) -> int:
    """Sum of a sequence of gram weights, each checked first."""
    return sum(check_grams(w) for w in weights)


def pounds_to_grams(pounds: float) -> int:
    """Convert pounds to whole grams, rounding to the nearest gram."""
    if pounds <= 0:
        raise ValueError("weight must be positive")
    return round(pounds * 453.59237)


def describe_weight(grams: int) -> str:
    """Human-readable weight such as '1.250 kg' or '320 g'."""
    grams = check_grams(grams)
    if grams >= 1000:
        return f"{grams / 1000:.3f} kg"
    return f"{grams} g"
