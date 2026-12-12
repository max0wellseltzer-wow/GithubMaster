---
name: lindy
description: Estimate how much longer a NON-perishable thing (an idea, technology, format, standard, institution) is likely to last from how long it has already survived - the Lindy effect, where expected remaining life grows with current age. Use this whenever Max weighs the durability or future-proofing of a technology/format/dependency/standard, asks "which of these is the safer long-term bet?", or wants to reason about how long something that doesn't wear out will persist. NOT for perishable things with a wear-out clock (people, hardware). Pairs with half-life.
---

# lindy

For things that don't age or wear out, survival is evidence of fitness: the longer something has already lasted, the longer it's expected to keep going. A file format readable for 40 years is a safer bet than a 2-year-old one; a 500-year-old book still in print will likely outlast this year's bestseller. This quantifies that intuition with the Pareto survival model and ranks candidates by expected longevity - a useful counterweight to recency bias when choosing what to build on.

## The tool (ships with this skill)

`lindy.py` - pure stdlib, deterministic, selftest 6/6:

```
from lindy import expected_remaining, rank_by_longevity
expected_remaining(age, alpha=2.0)      # alpha=2 -> remaining == age (classic Lindy)
rank_by_longevity({"unix": 55, "pdf": 32, "new-framework": 1})   # oldest-surviving first
python lindy.py --selftest
```

- **alpha** (>1) sets the strength: 2.0 is the classic "expected remaining == current age"; smaller alpha means a stronger effect; alpha<=1 means unbounded expectation.

## The crucial caveat

Lindy applies ONLY to non-perishable things - ideas, technologies, formats, standards, institutions, works of art. It is the OPPOSITE of anything with a wear-out clock: a person, a machine, a battery, a hard drive gets MORE likely to fail with age, not less. Point it at the right class of thing (durability of a format, longevity of a dependency, staying power of a standard) and it is a sharp antidote to chasing the new; point it at a perishable and it is simply wrong. It complements `half-life`, which models things that DO decay with age.
