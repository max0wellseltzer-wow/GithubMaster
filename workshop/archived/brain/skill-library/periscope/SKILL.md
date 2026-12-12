---
name: periscope
description: Finds each blocker in a text, names what it hides, and ranks the cheapest probe that would see past it (read-only call, one-row sample, log check, grep). Use this whenever Max is stuck waiting on something and wants the cheapest way to look around it. Pairs with measure-first, api-probe, probe-kit and pov-core.
---

# periscope

An AROUND lens of the point-of-view family (engine: pov-core). It looks over the wall instead of waiting for it to come down. Blocker phrases are found: blocked by, waiting on, can't, no access to, depends on, requires, missing, until, unclear whether, and if X fails. Each blocker is classed by the words of its sentence (access, data, job, person, knowledge) and given that class's cheapest probe with a cost. What it hides is the blocked object plus every later sentence that shares its words. Blockers are ranked cheapest first, then by how much they hide.

## The tool (ships with this skill)

```
python periscope.py --selftest
python periscope.py <file|text|plan> [--json]
```
```python
from periscope import apply
apply("status.md")["findings"][0]["probe"]
```
Example: `s0 'blocked by the missing API key' hides [the missing API key] + 1 later sentence(s); access probe (cost 2): make one read-only call with the keys you already hold (dry-run)`

## Uses and limits

- Probes come from a fixed table per class. They point at the cheapest kind of look, not the exact command.
- "Hidden" downstream work is matched by shared words, so it can over- or under-count.
- Data probes respect the house data rules (D71): no scripted Kraken pulls and no ETF-holdings scripts, even as a probe.
