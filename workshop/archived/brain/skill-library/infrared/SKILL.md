---
name: infrared
description: Ranks the warm items of a subject by activity heat (mention or edit counts weighted by an exponential recency decay) and shows where heat and raw frequency disagree. Use this whenever Max asks what is hot right now or what got the most recent attention. Pairs with fog-of-war, time-lapse, spotlight and pov-core.
---

# infrared

A SENSE lens of the point-of-view family (engine: pov-core). Normal reading counts how often something appears; infrared sees heat, which is activity weighted by how recent it is. Each mention or edit adds `0.5 ** (age / half_life)`, so a burst of recent activity outshines a pile of old activity. The lens ranks the warmest items and names the frequent ones that have cooled off.

## The tool (ships with this skill)

```
python infrared.py --selftest
python infrared.py <file|text|items.json> [--opt half_life=0.25] [--opt col=edits] [--json]
```
```python
from infrared import apply
apply(notes_text)["stats"]["warmest"]                      # hottest content word, text read as chronological
apply([{"name": "lane", "edits": 5, "age": 0}, ...], half_life=7)["stats"]["cooled"]
```
Example: `[infrared] (text) warmest word 'wrong' (half-life 25% of the text); 6 frequent word(s) cooled off`

## Uses and limits

- Text is treated as written in time order: the end counts as now. That fits logs and notes that grow at the bottom, and is wrong for files that grow at the top.
- Items need an age column (age, age_days, days, days_ago) and an activity column (edits, mentions, count, commits, hits, or `--opt col`). Without them the lens refuses.
- Heat depends on the chosen half-life. Try two values before trusting a ranking. Word matching is a heuristic that ignores stems and synonyms.
