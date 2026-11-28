---
name: pre-register
description: Freeze a hypothesis, its pass/fail bars, its failure control, "what would make me wrong", and the scoring CODE, and commit them to the permanent record BEFORE the run produces any number - so a result can be believed instead of cherry-picked. Use whenever Max says pre-register, pre-registered, falsifiable, honest test, "commit the hypothesis first", or whenever a run's output will be reported as evidence for or against an edge. The first half of the honest-research series (pairs with forward-score, test-a-condition, doubt-mind).
---

# pre-register

A result you can move the goalposts for is not evidence. Registration is moving them BEFORE you look. The whole value is in the ordering: bars first, number second.

## The ritual (before any scoring run)

1. **State the hypotheses with numeric bars.** H1 (primary) and any H2/H3, each ending in the EXACT statistic and threshold that decides it - e.g. "net-after-cost mean > 0 with |Newey-West t| > 2.50 at some hold in {1,2,3,5,10}". A bar with no number is not a bar.
2. **Give each a failure control.** The null/shuffle that MUST kill it if it is an artifact (e.g. "shuffling each name's signal in time must drive gross to ~0; real must beat >=95% of shuffles"). No control = no test.
3. **Write "What would make me WRONG"** in plain words - the concrete outcome that closes the lane for good. State your honest prior too.
4. **State multiplicity.** How many cells you will scan and the adjusted bar (Bonferroni ~2.8 for the single best of 5), not just the raw bar. Report the full ladder later, never only the winning cell.
5. **Freeze the CODE, not just the prose.** The scoring script is part of the registration. A prose pre-reg with a mutable scorer is not frozen.
6. **Commit it to git BEFORE the run exists.** `plans/PREREG_<name>_<date>.md` + the frozen code, landed to the permanent record ahead of any number. This is the step that makes it real. **Do it even when the run is blocked or deferred** - land the frozen pre-reg and mark `RUN STATUS: NOT YET RUN` with the one-line command to run it.

## After the run

- Compare to the frozen bars. **Do not move them.** If it clears, say so against the bar as written; if it fails, it is a clean negative - report it as one.
- Report the whole ladder/scan, every cell, so the reader sees the multiplicity you already declared.
- A pass promotes to forward testing, never straight to belief - hand off to the **forward-score** skill (in-sample is never promotion).

## Hard rules

- Never move a bar after seeing the result. Never rename H1 to match what won.
- **Never shrink the universe, lookback, or dtype to fit the machine** - that silently changes the test the bar was set for. If it will not fit in memory, defer it (see the long-job / memory-gating discipline), do not shrink it.
- If a finding is relayed from a peer or subagent, it is not a finding until re-verified against source (doubt-mind rule).

## The tool (ships with this skill)

`prereg.py` (in this skill's folder) scaffolds the artifact and PROVES the ordering from git history:

```
python prereg.py new <name> --dir plans              # write the PREREG_<name>_<date>.md template
python prereg.py freeze experiments/run.py           # sha256 of the frozen scoring code -> paste into the pre-reg
python prereg.py check plans/PREREG_...md experiments/..._result.json   # exits 1 if the result predates the pre-reg
python prereg.py --selftest                          # 8/8; every FAIL case is proven able to FAIL (3 plants killed)
```

`check` refuses a result that is not strictly younger than its committed pre-reg (anti-backdating), and refuses an uncommitted pre-reg (can't prove ordering) - the machine version of "commit it before the run exists". Since 2026-10-23 it also runs two checks harvested from K-Dense's science-superpowers `prereg.sh` (MIT):

- **ANCESTRY** - the pre-reg's freeze commit (the first commit that added the file) must be an ancestor of the result's commit. A commit date can be forged with `GIT_COMMITTER_DATE`; commit parents cannot. The selftest's forged-date case passes the date check and is caught only here.
- **INTEGRITY** - everything above `## RUN STATUS` must be byte-identical to the freeze commit. Moving a bar after the freeze and re-running looks honest by dates and ancestry; only this catches it. To change a hypothesis, write a new pre-reg.

## Proof it works (this workspace, 2026-10-13)

`plans/PREREG_longhold_reversion_2026-10-13.md` + `experiments/longhold_reversion.py` were committed to main (`de60619`) BEFORE the run could execute (the 12k-stock x 5y panel needed RAM the box did not have). H1/H2/H3 carried a family bar |NW t| > 2.50 (Bonferroni ~2.8 for the best of 5 holds), a time-shuffle failure control, and an explicit "what would make me wrong". The hypothesis is now provably older than its result.
