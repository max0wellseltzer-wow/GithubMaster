# Judging (2026-12-14): the saved workflow's Fascinate and Kill stages, run by hand

The Workflow tool is cut from this repo's sessions (commit 5e5a2087, Max's choice: 44 KB of every request). The
stages of `.claude/workflows/primordial-soup.js` were run as plain agents instead, with the same prompts and lenses.

| Judge | File | What it did |
|---|---|---|
| Fascinate | `fascinate.md` | read all 160 nursery children (seeds 7, 11, 13, 14) for one buildable thing GHM lacks |
| Kill, CORRECTNESS lens | `kill-correctness.md` | re-read the code and data behind six claims, to refute them |
| Kill, REPRODUCE lens | `kill-reproduce.md` | re-computed four claims with its own scripts (inline there) |

## Verdicts and what changed because of them

| Claim | Verdict | Change made |
|---|---|---|
| streak>=2 predicts a fix (~8x) | WEAKENED: it predicts a re-edit (~7x held out); a fix among re-edits only 1.35x; held-out fix lift 5.5x; "8 of 8" is one history | watch.churn docstring and section title say "edited again", not "fixed" |
| 16x on the newest 300 commits | WEAKENED: other base population (8.7x like for like); outcome is not a fix | wonders.md item 10 annotated |
| mizueth: 18% vs 1.5% | numbers reproduce; REFUTED as a hook: it fired on every edit | hatch template fixed (unknown atom = quiet; streak and added measured live); rehatched; quiet on LICENSE, README, a missing file, an unchanged hot file; fires on a hot file with 5 added lines |
| relative churn AUC 0.30 | a reversed signal, not "worse than chance"; size alone 0.83 | watch.churn comment says why |
| claims.files `path:N` | HOLDS; misses a range end past the file; flags pointers inside code fences | both fixed, red then green |
| watch.churn re-edited list | HOLDS; merges counted in the "last 10" | merges skipped, selftest with 6 empty commits |
| hybrid broke the plain soup's ceiling | REFUTED | soup.md item 10 marked refuted |

Kept by Fascinate: 1 of 160 (`nursery/seed-13/20-raphivex.md`): guards were only tested for refusing bad input,
never for letting ordinary work through. Built as `guard.sentinel --noise`: 29 guards (18 in loadout/guards, 11 in
.claude/hooks), none refuses a Read, `git status`, a test run, a small Edit or a small Write.

Not fixed (stated, not hidden): claims.files still flags a correct pointer to an older version of a file
("before my edit it was at `a.py:50`"), and nothing has bench rows to show claims.files or mizueth help a session.
