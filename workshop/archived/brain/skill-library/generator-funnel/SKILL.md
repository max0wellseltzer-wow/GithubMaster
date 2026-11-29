---
name: generator-funnel
description: Count where a candidate generator's candidates die - register each filter stage as a predicate with a decorator, push candidates through in order, record the FIRST stage that rejected (or raised on) each one, and print a stage funnel table (entered, killed, passed, kill percent, cumulative survival, example rejects) with flags WALL (kills everything), DEAD (kills nothing), ERRORS (raised, counted as deaths not hidden) and BOTTLENECK; any generator can also log died_at lines to JSONL and get the same table from the CLI. Use this whenever a rule or signal generator, a screener pipeline or a search returns nothing or too little, when Max asks where the candidates went, or instead of writing another diag.py that prints counts after each filter. Pairs with novelty-meter, metamorphose, measure-first and doubt-mind.
---
# generator-funnel

## The problem (2026-10-12/13)
The style-C session wrote six numbered diagnostic scripts (styleC/diag.py .. diag5.py, styleP_diag_tie.py) to answer
one question - where do the generator's candidates die? - each printing counts after one more filter, each lost with
the scratchpad (deep mine C 1.3 and direction 3). A stage that kills everything (a wrong unit) or nothing (a broken
check) is invisible until someone counts.

## Procedure
1. Wrap each stage of the generator as a predicate: `@f.stage("finite")`, in pipeline order.
2. `survivors = f.run(candidates, key=lambda c: c.name)`; print `f.table()`.
3. Read the flags: WALL first (a stage killing 100% of what reaches it is almost always a bug), then ERRORS (a stage
   that raises is a death you would otherwise lose in a try/except), then the BOTTLENECK, then DEAD stages.
4. Keep the log: `f.to_jsonl("funnel.jsonl")`; compare tables before and after a change with the CLI.
5. For a generator you cannot edit, have it write `{"id", "died_at"}` lines and run `python funnel.py log.jsonl
   --stages a,b,c` (a stage name not in the order is refused, so typos cannot hide deaths).

## Usage
```
from funnel import Funnel
f = Funnel()
@f.stage("even")
def even(x): return x % 2 == 0
out = f.run(range(100)); print(f.table())
stage                     entered  killed  passed   kill%  alive%  flags
even                          100      50      50   50.0%   50.0%  BOTTLENECK
python funnel.py funnel.jsonl --stages even,big,not_div7,positive
python funnel.py --selftest          # 10 PASS lines
```
Exit (CLI): 0 table printed, 1 a WALL stage, 2 bad input.

## Evidence
Selftest worlds: 100 integers through 4 stages give exactly 50 / 25 / 4 (raised) / 0 kills, a WALL and a DEAD stage
are flagged, and the JSONL round trip reproduces the table. Planted 3, caught 3 (exceptions swallowed as passes,
entered not reduced by kills, WALL flag dropped). No real generator was run (the styleC generator is not on main).

## Provenance
skill-foundry dry run 2026-10-16: "generator-funnel: PASSES ALL GATES" (finder top hit metamorphose norm 0.27).
Source: deepmine C 1.3 / direction 3 (rescued d7d9593f/diag*.py).

Pairs with novelty-meter (has the generator run dry?), metamorphose (stage lifecycle of one artifact),
measure-first, doubt-mind (chase one dead candidate by hand).
