---
name: epiphany-log
description: Records the moments a lens changed a conclusion, as before and after verdicts, by running lenses on a subject and flagging every polarity flip against the plain verdict, optionally appending to a JSONL log. Use this whenever Max cycles lenses and wants to know which ones actually changed his mind. Pairs with lens-carousel, council-of-views, view-saturation and pov-core.
---

# epiphany-log

A PLURAL lens of the point-of-view family (engine: pov-core). Cycling many lenses is only worth it when some of them change the conclusion, so this lens keeps the log of those moments. It runs named lenses, or a seeded sample of the family that can read the subject. It compares each lens's verdict with the plain verdict (the sign of a series' net move, or the surface tone of a text). A lens's verdict comes from its own structured output first: a `verdict`, `direction`, `polarity` or `sign` key in its stats, else the sign of a `slope`, `delta`, `net_move`, `change` or `drift` stat. Only when none exists is the verdict read from the words of its summary, and that row is marked LOW-CONFIDENCE (listed in `stats.low_confidence`). Every non-zero opposite verdict is an EPIPHANY, recorded with its before and after. Given records that already carry `before`/`after`, it scores those directly and lists the words each change added and dropped.

## The tool (ships with this skill)

```
python epiphany_log.py --selftest
python epiphany_log.py <series|text|plan> [--opt lenses=pinhole,prism --opt n=8 --opt seed=0 --opt log=PATH] [--json]
python epiphany_log.py <records.json>
```
```python
from epiphany_log import apply
apply(closes, lenses="foreshortening,prism,dutch-angle", log="epiphanies.jsonl")["stats"]["epiphanies"]
```
Example: `[epiphany-log] (series) 1 epiphany(ies) in 2 lens run(s)`

## Uses and limits

- A structured stat beats the words: a lens that says "distorted" but reports a positive slope reads as positive. The word fallback is still lexical, so read every LOW-CONFIDENCE EPIPHANY line before you accept it.
- Lenses that cannot read the subject are skipped silently. The log file is written only when `--opt log` is given.
- Lens runs on trading series are paper-only research.
