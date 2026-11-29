---
name: rashomon
description: Lines up several accounts of one event as slot-value facts (numbers, times, did or did not) and tabulates the slots where the accounts conflict. Use this whenever Max gets differing reports of what happened from sessions, logs or people. Pairs with blind-men-elephant, second-source, reproduce-before-rejudge and pov-core.
---

# rashomon

A PLURAL lens of the point-of-view family (engine: pov-core). Every witness tells it differently. Each account is reduced to slot-value facts: clock times (`time`) and weekdays/dates (`day`); numbers filed under their unit word (40 minutes, 5 bps), else under the noun they count (608 picks -> `pick`), else under the word before them (Sharpe was 3.4); and a yes or no for every content word that two or more accounts share, set to no when a negation comes within three words before it. An account that states several values for one slot keeps all of them (`hour = 8/15`), so agreement needs the same value(s) from every account that states the slot; different values are a CONFLICT. The table shows each slot's value per account and marks it CONFLICT, agreed, or silent for the accounts that do not mention it.

Survey 2026-10-24 (three accounts of one nightly refresh-cache run): the old last-value-wins store read the PC's "ran for 15 hours ... the 8 hour limit" as hour = 8 and called hour agreed 3/3, and "608 picks" at a sentence start fell into a bare `number` slot while the log's "0 picks" fell under the word before it, so number = 608 read agreed 2/3. Both are CONFLICT rows now (`hour: PC=8/15; Cloud=8; Log=8`, `pick: PC=608; Cloud=608; Log=0`).

## The tool (ships with this skill)

```
python rashomon.py --selftest
python rashomon.py <file|text|json> [--json]
```
Accounts are text blocks split on blank lines (`Name: ...` labels a block), a list of strings, or items with a `text` field.
```python
from rashomon import apply
apply("Ops: The job failed at 3 am.\n\nDev: The job did not fail; it ran at 4 am.")["stats"]["conflicts"]
```
Example: `CONFLICT time: Ops=3 am; Dev=4 am; Log=3 am`

## Uses and limits

- Facts are surface patterns. Paraphrases ("crashed" and "failed") are not matched as one slot, and the polarity rule misses negation that is far from its word.
- A conflict means the accounts differ. It does not say which one is right. Settle it with reproduce-before-rejudge or the raw logs.
