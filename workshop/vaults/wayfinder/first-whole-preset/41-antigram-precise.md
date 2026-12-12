type: result on the matching, lead on the git-line rate (session f-antigram, 2026-12-04)
status: done on branch f-antigram, not pushed
files: `loadout/kits/remember/antigram/antigram.base/antigram.py` (the scoring, bench and selftest), this ticket

# 41 antigram precise: the lesson fires on the incident's form, not on every commit

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

Why it serves the anchor: a hook that cries wolf on every commit is switched off, and then the repeat mistake (and
the turns spent undoing it) is paid again. A hook that speaks only near the incident stays on.

## Targets (written before the sweep, from the task)
1. Recall: incident commands matched by their own signature stay 10 of 10.
2. False alarms on ordinary commands under 1 in 200.
3. Matches on real git commit / push / reset lines that are not an incident's own command under 1 in 10.
Hold-out: half the real commands (half A, by crc32 of the normalised command text, so a repeated command never sits
in both halves) give the background and the threshold; half B is the report. Threshold rule, fixed before the sweep:
the lowest threshold on half A that meets targets 2 and 3.

## Reproduced first (the old code, unchanged, `antigram.py --bench`)
| Corpus | Ordinary false | Same act matched | Own recall |
|---|---|---|---|
| frozen copy of 2026-11-28 (`scratchpad/snap/projects`, 14 files, 568 commands) | 0 of 543 | 22 of 25 | 10 of 10 |
| live transcripts today (67 files, 3070 commands) | 0 of 2985 | 46 of 85 | 10 of 10 |
The first row is ticket 32's three numbers, exactly.

## Why ordinary commits matched (the cause)
- `git push` has 6 trigrams, so its "4 rarest" signature (`ush`, ` pu`, `pus`, `t p`) is just the word push: every push matched.
- All 4 trigrams present, anywhere in the line, was the whole rule. A short signature inside a long line matched
  whatever else the line said; nothing counted what the line had that the incident lacked (a branch, a real message).
- Rarity chose WHICH trigrams, but did not weigh them: `git ` cost as much as a rare word.

## The fix
A signature is every trigram of the incident command. The new command is cut into what the shell runs (parts between
`&& || ; | ) $(` and backticks, each quoted string, the whole line; heredoc bodies out). Each part is scored by weighted
Jaccard: weight of the shared trigrams over the weight of the trigrams either holds, a weight being
log((n+1)/(df+1)) over the simple commands of the background. Match at 0.38 or more. No allow list.

## Results (frozen copy of today's transcripts, 68 files, 3167 commands; half A 1653, half B 1514)
| Measure (half B, the report) | First version (K=4 rarest, all present) | New (0.38) | Target |
|---|---|---|---|
| Incident commands matched by their own signature | 10 of 10 | 10 of 10 | 10 of 10 |
| Ordinary commands that match | 0 of 1484 | 0 of 1484 | under 1 in 200 |
| git commit/push/reset lines that match | 17 of 27 | 0 of 27 | under 1 in 10 |
| Incidents caught by ANOTHER incident's signature (variants) | 4 of 10 | 6 of 10 | (not a target) |
The rule on half A picks 0.38 (A: 0 of 1596 ordinary, 2 of 46 git lines). Same code on the 2026-11-28 frozen copy,
half B: 0 of 257 ordinary, 0 of 9 git lines (first version 9 of 9), 10 of 10 own; its half A alone would pick 0.30.
Hook as a process: 10 calls in 0.311 s (about 31 ms each, Python start included); antigram.json 139,343 bytes.

The curve (threshold: half A ordinary false, git lines | half B ordinary false, git lines | variants caught):
```
0.20  6/1596 26/46 | 5/1484 17/27 | 8/10        0.38  0/1596 2/46 | 0/1484 0/27 | 6/10   <- picked
0.24  5/1596 19/46 | 1/1484 17/27 | 8/10        0.48  0/1596 2/46 | 0/1484 0/27 | 5/10
0.28  5/1596 15/46 | 0/1484 16/27 | 7/10        0.56  0/1596 0/46 | 0/1484 0/27 | 5/10
0.34  4/1596  7/46 | 0/1484  6/27 | 7/10        0.60  0/1596 0/46 | 0/1484 0/27 | 3/10
```
(every step of 0.02 is in the bench output). The trade: below 0.38 one more variant is caught (8 of 10 at 0.20 to 0.24)
and the git lines go back to 4 in 10 or more. Lost variants at 0.38: `git push` (its only sibling is the `hc send`
form, 0.12), `hc exec git commit --allow-empty -m probe` (0.36 against `git commit -m probe`), `hc exec git add -A`
(0.25), `hc file write` (0.03, no sibling at all). Every incident's own command still matches.

Selftest: 7 recall cases and 20 precision cases on a small made-up background, the weight order, and 5 edge cases
scored through `reply()` (the hook's own path) with a frozen slice of the real df (69 trigrams of half A, n 14986):
must match `git reset --hard origin/claude/x` (0.400 to 3 places, under 0.40) and `git push --tags` (0.402); must stay
silent on `git add -A` (0.366, uniform 0.500), `git commit -q -F -` (0.334) and a commit-by-heredoc line (0.366). It
also fails if THRESHOLD is not 0.38. Swept in a scratch copy at 0.26, 0.28, 0.30, 0.34, 0.36, 0.37, 0.39, 0.40, 0.42,
0.58, 0.60: it fails at each. Of the second reader's 23 mutations, 16 now fail it, among them threshold 0.28 to 0.36,
df ignored in `reply()`, parts ignored, weight squared, weight square-rooted, no lower-casing. 7 survive: heredoc not
stripped in `pieces()` (`simple()` and the whole line still strip it), `$(` not split, whole line not scored, df kept
only at 5 or more, and three that change only the bench (`SAME_ACT`, `GIT_ACT`, the pick rule), which `--bench`
covers, not the selftest.

Also fixed: `SAME_ACT` tested `-C` against lower-cased text, so `git -C x commit` never counted as the same act.

## Second reader
A skeptic reviewed the commit and found two weak tests; both reproduced exactly with their own commands.
1. "Selftest does not fail when precision regresses: any THRESHOLD from 0.28 to 0.58 passes." Reproduced: OK at 0.28,
   0.30, 0.36, 0.58; FAILED at 0.26 and 0.60. Cause: the selftest scored against a 30-command made-up background, so
   no case sat near 0.38. Fixed: the edge cases above, with real weights, bracket the threshold between 0.366 and
   0.400, plus the check that THRESHOLD is 0.38. Every value tried other than 0.38 now fails.
2. "The hook can ignore the rarity table and the selftest still passes." Reproduced: `data.get("df", {})` -> `{}` and
   `parts` -> `10**6` in `reply()` both printed ANTIGRAM OK; with uniform weights the frozen bench gives half B
   16 of 27 git lines matched (FAIL) instead of 0 of 27. Fixed: the edge cases go through `reply()` from a file, and
   `git add -A` is silent only because of the weights (0.366 weighted, 0.500 uniform). Both mutations now fail.
No number in the results changed: `--bench` on the frozen copy prints the same curve and half B line as before.

## What is a result and what is a lead
- RESULT: the cause (a short signature, all-present anywhere, no weights) and that the fix removes it: on half B the
  git lines go from 17 of 27 to 0 of 27 with ordinary 0 and own recall 10 of 10 both before and after.
- LEAD: the rate "under 1 in 10" itself. 0 of 27 is one session's lines; zero in 27 still allows a true rate near 1 in 10.
- LEAD: the 0.38 threshold. It sits just above 11 real git lines whose part `git add -a` scores 0.366 against
  `hc exec git add -A` (margin 0.014), and 18 whose `git commit -q -F -` scores 0.334 against `git commit -m probe`.
  The 2 lines still matched on half A are a part `git reset -q` at 0.559 against `git reset --hard`. The 568-command
  corpus alone would pick 0.30.

## Weakest point
All 73 git commit/push/reset lines come from one session (`-home-user/c10f0e1d...`), its subagents included, and the
halves split commands, not sessions (by session, every git line falls in one half). Half B is not a new project.

## Next decider
Transcripts from a second project (another repo's sessions, 20 or more commit/push/reset lines): run
`python -B loadout/kits/remember/antigram/antigram.base/antigram.py --bench workshop/bench/incidents.txt <that dir>`.
If its git lines stay under 1 in 10 at 0.38 with 10 of 10 own, the threshold holds; if not, pick per corpus at install.

## Not verified
- Whether a heeded lesson changes what a session does (no session was run with the hook on).
- An unasked commit or push whose text is an ordinary commit: it is no longer flagged, by design; no score can tell asked from unasked.
- PowerShell lines: the transcripts hold none, so PowerShell forms are tested only as the incidents' own text.
- Windows paths and CRLF in commands.
- The threshold under a much larger or smaller background (the weights scale with n; checked on 568 and 3167 commands only).
