---
name: mark-recapture
description: Estimate how many findings exist that NO finder caught, the way ecologists count fish they never saw - from two or more independent finders' lists (reviewers, miners, scanners, a mutation audit and a planted-bug run) compute Lincoln-Petersen and Chapman population estimates with a 95% interval, the unseen count, and Chao's lower bound from capture frequencies for 3+ finders, with the independence caveat printed beside every number. Use this whenever two subagents, reviewers or audits looked for the same kind of thing (bugs, unshipped items, Windows traps, lost skills) and Max asks whether we found them all, how many are still out there, or whether a third pass is worth it. Pairs with blind-spot-sweep, fermi-estimate and mutation-audit.
---
# mark-recapture

## Pitch [IMAGINED]
Tag 30 fish, release them, catch 40 later: 12 carry tags, so the lake holds about 30 x 40 / 12 = 100 fish - most
of which you never saw. Two independent searches for the same kind of finding are the two catches. If two code
reviewers each find 30 and 40 problems and agree on 12, about 40 problems neither of them found are still there.

## Mechanism [REAL]
Lincoln-Petersen N = n1 n2 / m; Chapman N = (n1+1)(n2+1)/(m+1) - 1 with variance
(n1+1)(n2+1)(n1-m)(n2-m) / ((m+1)^2 (m+2)); Chao (1987) N >= S + f1^2/(2 f2) over k finders. The selftest
simulates 300 bugs found independently at 35% and 45% and the mean Chapman estimate lands within 5% of 300.
Closest live skills: fermi-estimate (orders of magnitude from assumptions, no overlap data) and blind-spot-sweep
(lists unchecked areas, does not count unseen items). The metaphor gate first said FOLD INTO interval-merge because
my first wording used "overlap" and "confidence interval"; interval-merge merges time intervals, a different
computation - re-described plainly, the gate passed.

## Procedure
1. Make each finder's list of ids comparable (same naming: file:line, test id, item title) - one per line.
2. `python mark_recapture.py reviewer_a.txt reviewer_b.txt` (or `--counts n1 n2 m`).
3. Report N WITH the caveat: finders that share a method share blind spots, so N is a floor. Use a finder of a
   different kind (a planted bug run vs a reading review) to get closer to independence.
4. Many unseen -> another, DIFFERENT pass is worth it; about zero -> stop searching.

## Tool
```
python mark_recapture.py --counts 30 40 12
  finder 1 found 30, finder 2 found 40, both 12, seen 58
    Lincoln-Petersen N = 100.0
    Chapman N = 96.8 [64.5-129.0] -> about 38.8 unseen
    assumes independent finders; correlated finders make every N an under-estimate
python mark_recapture.py a.txt b.jsonl c.txt --key id
python mark_recapture.py --selftest      # 12 PASS lines
```

## Proof
Round 1 planted 10, caught 9 (the union "seen" was untested) - test added; round 2 planted 10, caught 10.

## Provenance
skill-foundry dry run 2026-10-16: `mark-recapture: PASSES ALL GATES (dry run - nothing created)` (top finder hit
fermi-estimate norm 0.15), after a first wording stopped at `FOLD INTO interval-merge (covers 56%)`.
Source [REAL: deep mine D section 1 item 3 - windows-port-audit and win_traps independently found the same 9 traps].

Pairs with blind-spot-sweep, fermi-estimate, mutation-audit, plant-the-bug.
