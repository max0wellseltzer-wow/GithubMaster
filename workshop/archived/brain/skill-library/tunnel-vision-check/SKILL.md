---
name: tunnel-vision-check
description: Measure how concentrated a text or plan is on one concept (Herfindahl share of content words) and list the standard checklist topics it never mentions. Use this whenever Max has a plan or write-up that may be fixated on one thing and skipping cost, risk, data or rollback. Pairs with blind-spot-sweep, fixation-point and scope-creep-check.
---

# tunnel-vision-check

A FOCUS lens of the point-of-view family (engine: pov-core). It measures how narrow the view is: the top concept's share of content words and of sentences, plus the Herfindahl index with its effective number of concepts. It flags TUNNEL when the top concept is in 60% or more of sentences or is 15% or more of content words. It then checks ten checklist topics by synonym (cost, risk, data, test, rollback, time, owner, failure, baseline, outcome) and lists the ones the text never touches.

## The tool (ships with this skill)

```
python tunnel_vision_check.py --selftest
python tunnel_vision_check.py <file|text|plan> [--json]
```
```python
from tunnel_vision_check import apply
apply(["download the stock bars", "rebuild the cache", "run the screener"])["stats"]["missing"]
```
Example: `[tunnel-vision-check] (plan) spread on 'downlo'; 7 of 10 checklist topics untouched: cost, risk, test, rollback, time, failure, baseline`

## Uses and limits

- Topic coverage is a synonym match on word stems. 'We will not lose money' counts as touching risk even if it says nothing useful about it.
- The checklist is generic, not domain-complete. A missing topic is a question to ask, not a defect.
