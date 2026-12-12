---
name: anchoring-detector
description: Measures how close the numbers estimated later in a text sit to numbers given early, against a log-uniform null, and names the anchor that pulls hardest. Use this whenever Max reads estimates, targets or forecasts that follow an early quoted number. Pairs with priming-detector, fermi-estimate, order-of-magnitude and pov-core.
---

# anchoring-detector

A **subconscious** lens: it checks whether early numbers pulled the later ones toward themselves. Numbers in the first third of the text are anchors and the rest are estimates. Each estimate's log distance to its nearest anchor (same unit first) is measured, and within 25% counts as close. Exact restatements are set aside. The null draws an estimate log-uniformly over the text's own number range. A binomial tail says whether estimates hug anchors more than chance (ANCHORED at p < 0.05 with 2+ close), and the anchor that captures the most is named.

## The tool (ships with this skill)

`anchoring_detector.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. `--opt split=0.33` sets where anchors end. Bare years, dates (10-15) and clock times (02:00) are not counted as numbers.

```
python anchoring_detector.py forecast.md
python anchoring_detector.py --selftest
```
```
from anchoring_detector import apply, binom_tail
```
Example: `[anchoring-detector] (text) ANCHORED: 4/5 later numbers within 25% of an early anchor vs 13% by chance (p=0.00113); 0 exact restatement(s) set aside; 40% pulls hardest (4)`

## Uses and limits

- Use it on a forecast, a target-setting note or a backtest-to-forward expectation, where a quoted in-sample number may have set the later guesses.
- A number near an anchor may be near for a real reason (the same quantity measured twice). The lens shows closeness, not causation.
- Unit matching is by the parsed unit only. "3.4" and "3.4 Sharpe" share none. Paper-only where the numbers are trading expectations.
