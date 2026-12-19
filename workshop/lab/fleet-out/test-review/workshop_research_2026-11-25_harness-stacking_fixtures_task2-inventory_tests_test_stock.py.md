I found no test that asserts nothing, asserts a mock, or repeats the code under test. All three can fail. By reading the code, two of them should fail right now because they hit real bugs. I could not run pytest, so every pass/fail below is worked out by hand.

**Code under test**
- `ship` refuses when `n >= have` (`inv/stock.py:12`). That means shipping exactly what you hold raises `ValueError` instead of leaving zero.
- `unit_cost` looks up `sku.upper()` (`inv/pricing.py:4`), but the keys in `COSTS` are lowercase (`inv/pricing.py:2`). So every price comes back as `0.0`.
- Unit sizes: dozen = 12, case = 24 (`inv/units.py:2`).

## `test_ship_all` (lines 3–5): real, should fail now
- Receiving 1 dozen gives 12 items, then the test ships 12 (`test_stock.py:4`). Because `12 >= 12` is true, `ship` raises (`inv/stock.py:12-13`), so the `== 0` check on line 5 is never reached.
- This test finds the off-by-one bug in `ship`. It is the only test that checks the boundary.
- Not flagged. The fix belongs in `inv/stock.py:12` (change `>=` to `>`), not in the test.

## `test_ship_too_much` (lines 6–9): can fail, but flagged as weak
- It can fail: if the stock check were removed, shipping 6 from 5 would not raise.
- **It would still pass if the behaviour broke in two ways:**
  1. It passes whether the check is `>` or `>=`, because 6 > 5 either way. It says nothing about the boundary. Only `test_ship_all` covers that.
  2. It never checks that stock is unchanged after a refused shipment. If `ship` reduced the stock and *then* raised, this test would still pass. It also matches any `ValueError`, including one from somewhere unrelated.
- **Change to make it real:**
  ```python
  def test_ship_too_much():
      l = Ledger(); l.receive("nut", 5)
      with pytest.raises(ValueError, match="not enough stock"):
          l.ship("nut", 6)
      assert l.lines["nut"] == 5
  ```
  Also make sure `test_ship_all` stays in place, since it is the boundary check that pairs with this one.

## `test_value` (lines 10–12): real, should fail now
- 2 cases is 48 items. The expected value is 4.0 × 48 = 192.0, which is correct for the intended prices (`inv/pricing.py:2`).
- The actual result is `unit_cost("gear")`, which looks up `"GEAR"` and gets `0.0`, times 48, which is `0.0`. So the assert on line 12 fails.
- This test finds the upper-case lookup bug. Comparing floats with `==` is fine here because 192.0 is exact.
- Not flagged. The fix belongs in `inv/pricing.py:4`.
- An optional extra: a test that an unknown SKU is valued at `0.0` would show whether the `0.0` fallback is intended.

## Summary
| Test | Can fail? | Flag | Action |
|---|---|---|---|
| `test_ship_all` | Yes, should fail now | — | Fix `stock.py:12` |
| `test_ship_too_much` | Yes | Passes in some broken cases (boundary, state after refusal) | Add `match=` and a check that stock is unchanged |
| `test_value` | Yes, should fail now | — | Fix `pricing.py:4` |

**NOT CHECKED:** whether a `conftest.py` or plugin patches `inv` and changes any of this. I only read the test file and `inv/stock.py`, `inv/units.py` and `inv/pricing.py`.
