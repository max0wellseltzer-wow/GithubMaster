"""Stock on hand: a dict of sku -> units."""


def reserve(stock: dict[str, int], sku: str, qty: int) -> None:
    have = stock.get(sku, 0)
    if qty > have:
        raise ValueError(f"not enough {sku}: want {qty}, have {have}")
    stock[sku] = have - qty


def reserve_all(stock: dict[str, int], lines: list[tuple[str, int]]) -> None:
    """Reserve every (sku, qty) line of an order."""
    for sku, qty in lines:
        reserve(stock, sku, qty)
