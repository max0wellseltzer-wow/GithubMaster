---
name: pollinator-routing
description: Pick which two skills to cross next by complementarity - for every pair (or a candidate subset) score = (1 - description similarity, so different jobs) x log2(1 + shared neighbourhood - third skills whose "Pairs with" names both, plus a shared family), excluding pairs already crossed and pairs where one is a composite of the other ("merged from", "hybrid of"), and return the top-k pairs with a one-line reason. Use this whenever Max asks which skills to cross, breed, hybridize or combine next, starts a cross-breeding or skill-sex wave, or wants "interesting but connectable" pairings instead of random or near-duplicate ones. Pairs with cross-breed, chimera, metaphor-to-algorithm, lineage-ledger and collision-registry.
---

# pollinator-routing

A pollinator does not visit flowers at random: it carries pollen between plants that are different enough to be worth crossing and close enough to be reachable. Crossing two near-duplicates gives a near-duplicate; crossing two unrelated skills gives a chimera nobody can use. This ranks pairs that do different jobs yet already share neighbours - the library itself says they belong in the same workflow.

## The tool (ships with this skill)

`pollinate.py` - stdlib + skill-finder's tokenizer, selftest 9/9, ~1 s on the 220-skill library:

```
from pollinate import load_library, route
for p in route(load_library(), top=5, crossed=["a+b"], only=None): print(p["pair"], p["score"], p["reason"])
python pollinate.py --top 5 [--crossed a+b,c+d] [--only a,b,c] [--root DIR]
python pollinate.py --selftest
```

- Similarity: TF-IDF cosine over name + description with the "Pairs with" clause removed (so listing a neighbour does not count as doing the same job).
- Neighbourhood: count of third skills naming both in any "Pairs with" line, +1 for a shared `<x>-family` / "the <x> family". Pairs with zero neighbourhood are never proposed.
- Exclusions: `crossed` ("a+b", "a x b" or tuples, any order); composites detected from "merged from / composite of / hybrid of / crossed from / fusion of" text in either SKILL.md.

Live run (top 5, 2026-10-15): signal-nulls x walk-forward-split 2.91, bootstrap-ci x walk-forward-split 2.91, garch-vol x kelly-sizing 2.71, deflated-sharpe x walk-forward-split 2.66, drawdown-stats x kelly-sizing 2.65 - each cos <= 0.05 and co-listed by 6-7 other skills.

## Uses and limits

Run it before a crossing wave, cross the top pair, then add it to `crossed` (or record it in lineage-ledger) so the next run moves on. Limits: hubs that many skills pair with (walk-forward-split, kelly-sizing) dominate - use `--only` to steer toward a theme; composite detection is text-based, so a hybrid whose SKILL.md never names its parents is not caught; a high score says "connectable and different", not "the offspring will be useful".
