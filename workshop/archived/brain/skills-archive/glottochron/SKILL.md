---
name: glottochron
description: Date when two copies of a text split, the way glottochronology dates when two languages split - from the share c of lines both copies still have (multiset, stripped, blank-free, CRLF-insensitive) and a per-day line retention r, t = ln(c) / (2 ln r) days with a 95% interval, r given or calibrated from a pair of known age, ONE-SIDED flagged when one copy simply contains the other (growth, not drift), and a directory mode that dates every file present in both trees, oldest split first. Use this whenever Max asks how long ago a repo copy and the global copy of a skill (or any two copies of a script or config) drifted apart, which copies diverged longest ago, or when two copies exist with no shared git history to ask. Pairs with skill-sync-audit, speciation and diff-patch.
---
# glottochron

## Pitch [IMAGINED]
Swadesh and Lees dated the split of related languages from how many of 100-200 core words they still share: each
language keeps a word with a steady probability per millennium, independently, so the shared share decays as
r^(2t). Copies of one file drift the same way - the repo copy of a skill and the global copy (memory
"skills are global": repo copies drift), a helper pasted into two projects, a config edited on two machines.

## Mechanism [REAL]
c = shared lines / sqrt(|A| |B|); t = ln(c) / (2 ln r); interval from c +- 1.96 sqrt(c(1-c)/n). The selftest
drifts a 600-line text for 20 days at r = 0.99 per copy and recovers 20 +- 3 days with the interval covering the
truth; calibration recovers r = 0.98 within 0.004. Closest live skills: speciation (needs git: commits since the
merge-base) and skill-sync-audit (says copies DIFFER, not since when). This dates copies with no common history.
Limits: assumes both copies change at similar rates; a copy that only grew is ONE-SIDED (no date); r must come from
a calibration pair or an honest guess - say which.

## Procedure
1. Pick r: calibrate on a pair whose split date you know (`--calibrate old_repo_copy old_global_copy 6`), else
   state the assumed r.
2. `python glottochron.py <repo>\.claude\skills <home>\.claude\skills --glob SKILL.md --retention R`.
3. Read oldest first; ONE-SIDED rows mean "one side grew" - sync by landing, no date needed.

## Tool
```
python glottochron.py A B --retention 0.99
  retention 0.99000 per day; t = ln(c) / (2 ln r)
     20.7 days [17.9-23.6]  shared 66.0%  SKILL.md
python glottochron.py DIR_A DIR_B --glob "*.md" --calibrate A0 B0 30
python glottochron.py --selftest      # 12 PASS lines
```
(Example numbers are of the selftest's simulated 20-day split; no real run was made.)

## Proof
Round 1 planted 10, caught 7 (denominator, blank lines / CRLF in files untested; one equivalent) - 2 tests added;
round 2 planted 10, caught 9; the miss (`c >= 1` -> `c > 1`) is equivalent (ln 1 = 0 gives -0.0 == 0.0).

## Provenance
skill-foundry dry run 2026-10-16: `glottochron: PASSES ALL GATES (dry run - nothing created)` (top finder hit
fermi-estimate norm 0.22). metaphor.py on the reduced mechanism: BUILD.

Pairs with skill-sync-audit, speciation, diff-patch, minhash.
