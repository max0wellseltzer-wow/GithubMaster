---
name: weak-signal
description: Finds low-frequency terms in a text or log whose rate in the recent window rose against the baseline window, with a smoothed rate ratio. Use this whenever Max scans notes, logs or headlines for a faint topic that is just starting to grow. Pairs with novelty-meter, precursor-scan, changepoint and pov-core.
---

# weak-signal

A TIME lens of the point-of-view family (engine: pov-core). Loud topics are already seen; the useful early warning is a rare word that has started to appear more often. The lens splits ordered lines into a baseline and a recent window, and for every content word computes a smoothed per-token rate ratio and a Poisson excess z. It keeps only terms that are rare overall, appear at least twice recently and at least doubled their rate, and names the loud terms it left out.

## The tool (ships with this skill)

```
python weak_signal.py --selftest
python weak_signal.py <log|notes file|text> [--opt recent=0.3] [--opt max_total=6] [--opt min_recent=2] [--json]
```
```python
from weak_signal import apply
[f["term"] for f in apply("nightly.log", recent=0.25)["findings"]]
```
Example: `'vpn': 0 in baseline -> 5 recently, rate x41.3, z +2.37, first seen unit 30`

## Uses and limits

- Single words only, no phrases or synonyms. "timeout" and "timed out" are separate terms.
- Order is the line order of the file. A log sorted any other way gives nonsense.
- Short texts (a few sentences) rarely clear min_recent, which is the honest answer: not enough data.
