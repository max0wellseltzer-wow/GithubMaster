I couldn't find any of the code these tests call. `tests/conftest.py` (where `make_bars` comes from) and `autotrade3/market/bars.py` aren't at `…/long-task/` or at the repo root. So what `make_bars` returns by default (I assume a rising ramp), the `Reading` API (`value`, `status`, `is_proven`) and the `conditions` module are all **NOT CHECKED**. The review below rests only on what the test file itself shows.

The tests are mostly real. None asserts nothing, none asserts a mock, and none repeats the code under test. Three are weak and one has a small gap.

## Test by test

| Test | Can it fail? | Verdict |
|---|---|---|
| `test_rsi_is_100_on_a_rising_ramp` (:17-20) | Yes. It checks both `is_proven` and that the value is within 1e-9 of 100. | Real, assuming `make_bars(60)` rises (NOT CHECKED). |
| `test_rsi_is_0_on_a_falling_ramp` (:23-25) | Yes, if the value is wrong. | **Weak.** See 1. |
| `test_rsi_without_enough_history_is_a_status` (:28-29) | Yes. | **Weak at the boundary.** See 2. |
| `test_rsi_of_a_flat_series_is_undefined_not_a_number` (:32-34) | Yes. It checks the status and `not is_proven`. | Real. |
| `test_rsi_uses_wilder_smoothing` (:37-40) | Yes. | Real. Details below. |
| `test_up_streak_counts_closes_above_the_close_before` (:43-46) | Yes. It covers an up run after a reset (3), a down run (−2) and an equal close that resets (0). | Real. |
| `test_the_features_are_named` (:49-52) | Barely. | **Weak.** See 3. |
| `test_momentum_group_has_three_members_and_no_conflict` (:55-60) | Yes. | **Weak in its classification part.** See 4. |
| `test_momentum_is_unknown_without_history` (:63-64) | Yes. | Real. |

### How I checked the Wilder test (:37-40)
I worked the RSI out by hand from the closes at :38-39:
- **Wilder smoothing, seeded with the plain average of the first 14 changes:** 70.46 → 66.25 → 66.48 → 69.35 → 66.29 → **57.92**. That matches the expected value at :40.
- **Plain 14-period average of the last 14 changes (Cutler's RSI):** about 59.8. That is outside the ±0.05 tolerance.

So the test does tell Wilder's method apart from the common wrong one. Its one weakness is that it uses a single series with only five smoothing steps.

## Flagged tests and the change that makes each real

**1. Falling ramp (:25): the status is never checked.**
An implementation that returns `value=0.0` with a non-proven status (for example `UNDEFINED`, because the average gain is 0) would pass.
Fix:
```python
r = bars.rsi(falling, 14)
assert r.is_proven and abs(r.value) < 1e-9
```

**2. Not enough history (:29): 10 bars is far below the threshold.**
An off-by-one error, such as requiring 14 closes instead of 15 or 16 instead of 15, still passes. RSI over 14 periods needs 14 changes, which means 15 closes.
Fix: test both sides of the boundary.
```python
assert bars.rsi(series([1.0 + i for i in range(14)]), 14).status is Status.INSUFFICIENT_DATA
assert bars.rsi(series([1.0 + i for i in range(15)]), 14).is_proven
```

**3. Features are named (:49-52): this passes when the feature computes the wrong thing.**
The test only checks that the name is in the set and that the reading `is_proven`. A `"rsi14"` entry that runs with the wrong period, or computes some other indicator, still passes. The test is also silent on `"streak"` through `features()`.
Fix: compare against the direct calls.
```python
b = bars.from_bars("SPY", make_bars(60))
f = bars.features(b, ["rsi14", "streak"])
assert f["rsi14"].value == bars.rsi(b, 14).value
assert f["streak"].value == bars.streak(b).value
```

**4. Momentum group (:58-60): only the "overbought" branch is ever classified.**
The `oversold` and `momentum_neutral` conditions could have swapped or broken thresholds and the test would still pass. `conflicts() == {}` is also only checked on that one input. A conflict would most likely show up near a threshold, and no such input is tested.
Fix: add a falling ramp that should be `"oversold"` and a series that goes up and down with RSI near 50 that should be `"momentum_neutral"`. Assert `conflicts() == {}` on each.
```python
down = conditions.classify(bars.from_bars("SPY", make_bars(400, start=200.0, step=-0.1)))
assert down.groups["momentum"] == "oversold" and down.conflicts() == {}
flat_osc = series([100 + (1 if i % 2 else -1) for i in range(60)])
mid = conditions.classify(flat_osc)
assert mid.groups["momentum"] == "momentum_neutral" and mid.conflicts() == {}
```
Check the thresholds in `conditions` before using the up-and-down series, because I couldn't read them (NOT CHECKED).

## Smaller note
- `series()` (:11-14) only gives correct dates for up to 59 bars; past that the February day goes above 28. Every caller uses at most 30 bars, so nothing breaks today.
