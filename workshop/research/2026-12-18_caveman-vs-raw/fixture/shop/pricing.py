"""Prices in whole cents."""


def line_total(price_cents: int, qty: int) -> int:
    if qty < 0:
        raise ValueError("qty must be 0 or more")
    return price_cents * qty


def apply_coupon(total: int, coupon: dict | None) -> int:
    """coupon: {"kind": "percent", "value": 15} or {"kind": "flat", "value": 500} (cents). Never below 0."""
    if not coupon:
        return total
    if coupon["kind"] == "percent":
        return total - total * (coupon["value"] // 100)
    if coupon["kind"] == "flat":
        return max(0, total - coupon["value"])
    raise ValueError(f"unknown coupon kind: {coupon['kind']}")


def cart_total(lines: list[tuple[int, int]], coupon: dict | None = None) -> int:
    """lines: (price_cents, qty) pairs."""
    return apply_coupon(sum(line_total(p, q) for p, q in lines), coupon)
