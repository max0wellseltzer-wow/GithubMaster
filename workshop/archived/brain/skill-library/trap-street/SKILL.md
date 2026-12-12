---
name: trap-street
description: Plant mapmakers' trap streets in a COPY of a CSV dataset - k seeded trap rows cloned from real rows with a fake key that occurs nowhere and numeric values that occur nowhere, sealed in a private traps.json with per-column trap sums - then prove whether any output was derived from that copy - DERIVED when a report names a trap key or value, NOT-FOUND otherwise, and for a reported total INCLUDES-TRAPS (computed from the trapped copy), EXCLUDES-TRAPS (computed from other data or a cached answer) or NEITHER. Use this whenever a subagent, peer session or job is handed a dataset and its report must provably come from that data, when Max asks "did it actually read the file?", "is this number from our data or made up?", "was this cached?", and to trace where a shared copy of a dataset ended up. Paper-only research. Pairs with brood-parasite-check and receipt-vault.
---
# trap-street

## The pitch [IMAGINED]
Mapmakers once drew a fake street (Agloe, New York, is the famous paper town) so a competitor's copied map gave
itself away. A subagent told to "rank these 500 symbols" can return a plausible ranking without reading the file, or
from a stale cache. If the copy it got contains three invented symbols, an honest full ranking must mention them or
its totals must include them.

## The mechanism [REAL]
Seeded trap rows (template row, fake pronounceable key not in the data, every numeric column nudged 0.3-3% to a value
not in that column, same decimals), a sealed record of keys, values, row positions, per-column trap sums and both
files' sha256; detection by bounded regex (a longer number containing a trap value is not a hit) and an aggregate
test: reported = original total + trap sum -> the copy was used; reported = original total -> it was not. Closest
live skills: fake-secret-sentinels plants fake secrets to catch leaks of credentials, brood-parasite-check plants a bad
record to test a guard, receipt-vault seals inputs; none proves that an output was computed from a given copy.
Where it applies: this session handed data to many subagents on 2026-10-16 and could only trust their reports.

## Procedure
1. `plant` a copy for the consumer; keep traps.json private (do not pass it along, do not paste trap keys).
2. Give the consumer the trapped copy only.
3. `detect` on its report. A row-level report that never mentions any trap while claiming to cover every row was
   not computed from the copy. For totals pass `--original` and `--reported col=value`.
4. Strip trap rows before any real use of numbers derived from the copy (the seal lists them), or never use them.

## The tool
```
python trap.py plant --in prices.csv --out prices_for_agent.csv --traps traps.json --key symbol --k 3 --seed 7
planted 3 trap rows into prices_for_agent.csv; seal in traps.json (keep it private)
python trap.py detect --traps traps.json agent_report.md
agent_report.md: DERIVED [('key', 'BAKOV')]
python trap.py detect --traps traps.json --original prices.csv --reported volume=10000
aggregate volume: EXCLUDES-TRAPS
python trap.py --selftest
```
(The output lines above are illustrative; the key is whatever the seed produces.) detect exits 0 only when every
file is DERIVED and the aggregate, if asked, INCLUDES-TRAPS.

## Proof
Selftest 15/15: original untouched; 3 rows added at the sealed positions; keys new and upper-case like the data;
trap values absent from the original; same seed same traps; a report naming a trap is DERIVED, one from other data
NOT-FOUND; a trap value alone is found; a longer number containing it is not; totals INCLUDES / EXCLUDES / NEITHER;
a fake name and a trap value skip ones already present; an unknown key column refused.
Planted 5, caught 5 (value collisions allowed, name collisions allowed, substring matching, aggregate formula wrong,
unseeded RNG).

## Pairs with
brood-parasite-check, receipt-vault, fake-secret-sentinels, peer-verify, cold-replication.

## Provenance
- skill-foundry dry run 2026-10-16: `trap-street: PASSES ALL GATES` (finder top hit speed-proof norm 0.30 vs 0.6; metaphor BUILD; no collision).
- OUT THERE extra (cartography copyright traps), built for the N2 claims group.
