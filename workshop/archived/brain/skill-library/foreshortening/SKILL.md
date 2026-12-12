---
name: foreshortening
description: Measures how recency inflates the apparent importance of near items (recent move rank inside a short window versus across the full history, and the recency slope of item scores). Use this whenever Max reacts to the latest bar, result or complaint as if it were the biggest. Pairs with rear-view-mirror, telephoto-compression, base-rate-view and pov-core.
---

# foreshortening

A DISTORT lens of the point-of-view family (engine: pov-core). Things close to the viewer look bigger. For a series, the lens takes the latest move and the biggest move of the recent window and compares two numbers: the move's rank inside the window (how big it looks up close) and its percentile across the whole history (how big it is). Recency inflation is 1 minus that percentile. For dated items, it measures how much score rises with recency (Spearman of age against score) and re-ranks the items after removing the linear age trend.

## The tool (ships with this skill)

```
python foreshortening.py --selftest
python foreshortening.py <series|items.json> [--opt window=6 --opt col=score] [--json]
```
```python
from foreshortening import apply
apply(closes, window=10)["stats"]   # inflation, window, recent_scale, latest_pct
apply([{"name": "r0", "age": 0, "score": 9.0}, ...])["stats"]["demoted"]
```
Example: `[foreshortening] (series) the window's biggest move sits at the 96% full-history percentile; recency inflation 4% (0% = it really is the biggest)`

## Uses and limits

- Moves are absolute one-step differences. Volatility regimes are not modelled, so a calm history makes any recent wiggle look inflated, and that is exactly the effect being measured.
- Items need an age column (age, age_days, days, days_ago). The age adjustment is a linear fit.
- Trading series are paper-only research.
