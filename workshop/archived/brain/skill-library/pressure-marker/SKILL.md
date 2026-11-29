---
name: pressure-marker
description: Finds urgency markers such as asap, exclamation runs and capitals per sentence and flags where pressure sits on a decision, with the pressure trend through the text. Use this whenever Max reads a rushed prompt or a decision made under time pressure. Pairs with gut-check, slip-detector, attention-tempo and pov-core.
---

# pressure-marker

A **sense** lens for time pressure: it feels where a text is hurrying. Each sentence gets a pressure score: +1 per urgency word (asap, now, urgent, tonight, no time...), +1 per exclamation mark (up to 3 per run) and +0.5 per shouted word, where acronyms the text uses three or more times do not count. A sentence that also carries a decision verb (merge, ship, delete, launch, buy, sell, stop...) is a PRESSURED DECISION. The trend is the least-squares slope of pressure over sentence order, so you can see whether the text heats up toward its decisions.

## The tool (ships with this skill)

`pressure_marker.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python pressure_marker.py prompt.md
python pressure_marker.py --selftest
```
```
from pressure_marker import apply, pressure   # pressure(sentence, acronyms) -> (score, urgent words, bangs, shouted)
```
Example: `PRESSURED DECISION #5 p=5.5 urgent: now/tonight, 3x !, shouted: NOW | decision 'Merge' | Merge it NOW and ship tonight!!!`

## Uses and limits

- Use it on a rushed prompt, an incident thread or a go-live note. Each PRESSURED DECISION is a place to slow down and check the receipt first. gut-check measures emotion and this lens measures urgency.
- "now" and "today" are often plain time words, so a single hit is weak. Look at the sentences with p of 2 or more.
- Pressure is read from the words only. A calm sentence can still sit on a real deadline. Paper-only where the decision is a trade.
