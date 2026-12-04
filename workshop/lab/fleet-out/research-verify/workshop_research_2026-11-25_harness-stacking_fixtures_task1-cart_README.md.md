The note names **no sources**. The whole file is two lines (README.md:1–2), with no links, citations or references. So none of its claims can be checked against a named source. Below I list each claim and what the nearby repository files show instead.

| # | Claim (README.md) | Source named | Verdict |
|---|---|---|---|
| 1 | The package is called "shop" (README.md:1) | None | No source to check. The repo partly backs it up: `shop/cart.py` exists, and `tests/test_cart.py:1` has `from shop.cart import Cart`. |
| 2 | "Tiny cart library." (README.md:2) | None | No source to check. The repo backs it up: `shop/cart.py:1` is `"""Cart totals."""`, and `shop/cart.py:4–17` defines a `Cart` class with `add`, `subtotal`, `discount` and `total`, 17 lines in all. |
| 3 | "Tests: `python -m pytest -q`." (README.md:2) | None | No source to check. A pytest-style test file exists at `tests/test_cart.py`, with `def test_qty_counts():` at line 2. **NOT CHECKED:** I couldn't run the command to see whether it works or passes. |

The README doesn't say the tests pass, but they probably wouldn't. `shop/cart.py:11` is `return round_cents(sum(p for _, p, q in self.items))`, which adds up prices but never multiplies by `q` (the quantity). `tests/test_cart.py:3–4` adds `("pen", 2.5, qty=4)` and expects `c.subtotal() == 10.0`. From the code, that subtotal would be 2.5, not 10.0. This may be a bug planted on purpose, since the path is `fixtures/task1-cart`. I haven't confirmed that, and I haven't run the tests.

**NOT CHECKED:** I didn't read `shop/tax.py` or `shop/money.py`, which `shop/cart.py:2–3` imports. I also can't list the directory, so other files there may contradict or add to the README.
