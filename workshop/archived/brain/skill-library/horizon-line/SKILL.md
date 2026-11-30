---
name: horizon-line
description: Separates what falls inside the next decision horizon from what lies beyond it by parsing time words and dates per step or sentence, with undated steps placed by assumed pace. Use this whenever Max has a plan or note and asks what actually needs deciding now. Pairs with triage, long-now, view-from-the-end and pov-core.
---

# horizon-line

A TIME lens of the point-of-view family (engine: pov-core). It draws the horizon at N days. Everything on the near side needs a decision now, and everything beyond can wait. Each plan step or sentence gets a days-ahead estimate from its time words (today, tomorrow, next week, in 3 months, Q3, eventually, ISO dates; a past date counts as 0, already due). Plan steps with no time word are placed by assumed pace and marked `assumed`. Text sentences with none stay `undated`.

## The tool (ships with this skill)

```
python horizon_line.py --selftest
python horizon_line.py <file|plan|text> [--opt horizon=7 --opt pace=1 --opt today=2026-10-16] [--json]
```
```python
from horizon_line import apply, days_ahead
apply(["fix the cache today", "review in 2 weeks", "rewrite eventually"])["stats"]   # inside, beyond, undated, first_beyond
```
Example: `[horizon-line] (text) 1 inside the 7-day horizon, 0 beyond, 6 undated`

## Uses and limits

- Time words are parsed with a fixed regex table. Phrases like "after the next release" or "when the data lands" are not dates, so they come out undated.
- When a step names several times, the earliest one wins.
- Positions under an assumed pace are a guess. Read a plan full of `assumed` steps as an order, not as a schedule.
