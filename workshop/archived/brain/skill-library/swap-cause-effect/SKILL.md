---
name: swap-cause-effect
description: Finds cause and effect pairs in a text, writes each one reversed and grades the reversal by tense order and measurability. Use this whenever Max reads a because-story and wants to know if the arrow could point the other way. Pairs with remove-the-hero, inflate, child-why-chain and pov-core.
---

# swap-cause-effect

A MUTATE lens of the point-of-view family (engine: pov-core). Each causal claim (because, since, due to, so, therefore, leads to, drives, if) is split into cause and effect and then written backwards. The reversal gets one of four grades. time-locked: the cause is past and the effect is future, so the reverse would run backwards in time. selection-risk: a measured number justifies a decision, so wanting the decision may have picked the number. converse: an if-rule, whose reverse does not follow. open: nothing fixes the direction.

## The tool (ships with this skill)

```
python swap_cause_effect.py --selftest
python swap_cause_effect.py <note.md|text> [--json]
```
```python
from swap_cause_effect import apply
v = apply(text); [(f["cause"], f["effect"], f["grade"]) for f in v["findings"]]
```
Example: `[swap-cause-effect] (text) 2 causal claims; 0 could plausibly run the other way (converse 1, time-locked 1)`

## Uses and limits

- Clauses are split with regexes on connectives. Long sentences with several connectives are split at the first one only.
- Tense is read from markers (was, -ed, will, next). A claim stated in the present tense is graded open.
- "Time-locked" also notes when a past measurement may have been chosen for a future decision. A backtest picked to justify a launch is the classic case. Backtest claims are paper-only.
