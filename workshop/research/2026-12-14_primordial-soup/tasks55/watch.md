# 55 tasks, band WATCH, CHECKS & GUARDS (11 tasks, 2026-12-14)

Each entry: what, evidence (command, key output line), status.
Measurements ran on the primordial worktree's history: 2200 commits, 2026-11-14 to 2026-12-14.
The history probes ran from a throwaway script outside the repo (/tmp), not kept.

1. **Re-edited list in watch.retro.** retro, reverts and timeline did not track re-edits. timeline's "streak" means days in a row with a commit. The re-edited list moved into a shared `watch_churn.reedited(top, last=10, least=2)`. churn's table and retro's report both call it now. retro has a new line, "re-edited, likely next to change", with a selftest check (b.py x2).
   Evidence: `python -B watch_retro.py <repo>` prints `re-edited, likely next to change: .../matter.py x3, .../primordial.py x2`. `--selftest` prints `WATCH RETRO OK`.
   Status: FIXED.

2. **Relative churn column in watch.churn (Nagappan & Ball).** Each hotspot row now shows churned lines / current lines. One extra `git log --numstat --no-renames` call gives the churned lines. New helper: `churned(top, days)`. In the selftest, a rewritten file (flip.py) must show 3.0 and a growing one (hot.py) 1.0. Red: with `churned` stubbed to empty, the selftest prints `relative churn wrong` / `WATCH CHURN FAILED`. Green: `WATCH CHURN OK`.
   Evidence on GHM: `127 x 5008 = 636016    4.4  workshop/vaults/pieces/pieces.canvas` and `136 x 549 = 74664    4.0  workshop/maps/PIECES.md`. Both generated maps were rewritten about 4x over. Most code sits at 1.0 to 1.6.
   Status: FIXED.

   REVERTED by the coordinator: wonders.md item 5 measured relative churn on GHM's own held-out history at AUC 0.30
   (worse than chance; absolute churn 0.74). A column that points the wrong way was taken back out.

3. **Every-folder README check.** No check catches a loadout kind folder that has lost its README. `checkupGHM.kinds()` only checks that the root README's kinds table names each `loadout/<kind>/` folder. `layout/guard.py --homes` only covers folders listed in workshop/maps/HOMES.txt, and the only loadout home there is `loadout/presets/experiments/drafts`. Nothing tests `loadout/<kind>/README.md` or `loadout/kits/<group>/README.md` with is_file.
   Today: all 8 kinds and all 8 kit groups have a README. Missing READMEs are all at the thing level, by design: checks 21, skills 15, guards 14, plugins 4, starts 3, presets 2.
   Evidence: `for d in loadout/*/; do [ -f $d/README.md ] || echo $d; done` prints nothing.
   Status: FOUND. The gap is a few lines in checkupGHM.kinds(), which is outside this band's files.

4. **gray-goo-guard false positives.** The guard is brain/skill-library/gray-goo-guard/gray_goo_guard.py. It matches raw lines, so it cannot tell code from a string or a comment. A probe file got 3 KILL-grade SELF-COPY findings and every one was false: a regex literal `re.compile(r"shutil\.copy\w*\(\s*__file__")`, a bait string `"shutil.copy(__file__, 'y')"`, and a comment `# this tool never calls shutil.copy on __file__`. matter.py with its markers stripped gave 2 more: lines 78 and 684.
   On loadout/ it reports 1620 findings (1549 INSTALL, 24 SELF-COPY, 28 SELF-SPAWN, 19 OVER-CAP), verdict KILL. Some of the SELF-COPY hits are comments too, for example hookkit.py:46 and fractal.py:515.
   Evidence: `python3 -I gray_goo_guard.py /tmp/goo-watch` prints `5 finding(s); VERDICT KILL`.
   Suggested fix: for .py files, match only the code. Blank out comments and string tokens with `tokenize` first, and put the probe in the selftest as the red case.
   Status: FOUND. The guard lives in the brain repo, outside this band's files, so it was not edited.

5. **Kill count (which guard refused most).** A refusal ledger already exists: `<git dir>/notice-ledger.jsonl`. dupes.graph, check_gate and herdr_guard write to it, and the skill refusal-digest reads it. The layout guard does not write to it. It did not name itself either, so its refusals reached transcripts as unnamed "PreToolUse:<Tool> hook error" text.
   Count from this project's transcripts: 10 refusals. layout: 6 (unnamed). dupes.graph: 4. Ledgers in all worktrees: 2 lines, both dupes.graph.
   Fix: every layout refusal now starts with `REFUSED (layout): `, the same form as dupes.graph. Future counts and allergistGHM's needle can now find it. A new selftest case checks the text. Red, with the old deny(): `FAIL a refusal names the guard`. Green: `guard selftest: ok`.
   Not done on purpose: writing layout refusals into the ledger. rebuild.notice shows every ledger line to Max, and layout refusals are the most frequent kind, so that would be a notice-policy change for Max to make.
   Status: FIXED (naming). The ledger gap is FOUND.

6. **Stammering name (inbreeding alarm).** I searched tracked paths outside archived for a folder that repeats its parent's name. Three are the kit pattern by design: kits/watch/watch, kits/guide/guide, kits/mirror/mirror. One is not: `loadout/skills/guards/guards/` holds 406 files. Its 12 skill folders repeat 12 of the 14 in `loadout/skills/guards/`, and all 12 differ: the inner copy has evals but no SKILL.md or RESULTS.md. Both arrived in one commit, b0c36313 (2026-12-04, skill catalogue). No code names the path `guards/guards`. dupes.clones compares only Python names and bodies, so it cannot see this twin.
   Evidence: `git ls-files | (repeat-segment scan)` prints `406 loadout/skills/guards/guards`.
   Status: FOUND. It is a stale half-copy inside loadout/skills, outside this band's files. The likely fix is to delete it after Max agrees.

7. **Bak-Sneppen avalanches.** For each commit, I counted the fix commits among the next 10 that touch one of its files. Logs and generated maps were left out. Of 1290 commits, 1161 set off no fix. The rest: 1 fix 105, 2 fixes 16, 3 fixes 7, 5 fixes 1. The top 5% of commits are followed by 61% of all follow-up fixes, so fixes come in heavy-tailed bursts, as the avalanche model predicts. The biggest burst (5) followed 6f967f62 "one layout guard, a checks kind, and no second copy". The next two (3 each) followed the loadout/workshop move ede90e30 and rebuild.notice d0098180.
   Status: DONE (measured).

8. **Lindy effect.** I took the files alive 15 days ago (outside archived) and grouped them by their age then. Files under 2 days old: 6% deleted since, 44% changed since. Files 2-5 days old: 0% deleted, 17% changed. Files 5-10 days old: 0% deleted, 15% changed. Files 10 days or older: 0% deleted, 41% changed. Only the newborns ever died, which fits Lindy. The oldest files change as often as newborns: they are the hub files (guard.py, benchGHM.py, README). That fits the re-edited and hotspot lists, not age alone.
   Status: DONE (measured).

9. **Red-queen dynamics (guards against what slips past them).** 72 of 2200 commits touch loadout/guards. Commits per guard: layout 42, mainpush 19, dupes 18, rules 15, guard 14, secrets 13. The layout guard changed on 13 of the 30 days the repo has existed. Only 3 subjects say a hole or bypass was closed, so keyword counts undercount the arms race. The proof is the edit rate: the guard every session meets is the one that never stops changing.
   Status: DONE (measured).

10. **Conway's law.** 1379 of 2200 commits carry a Claude-Session trailer, from 139 distinct sessions. The folders the most sessions touched: workshop/bench 90, loadout/kits 89, workshop/vaults 77, loadout (top files) 62, workshop/maps 59, loadout/presets 48, README.md 46, .claude/hooks 36. The structure that carries the coordination (bench logs, maps, root README) is where sessions meet. These are the same files that need merge=union in .gitattributes.
   Status: DONE (measured).

11. **Bus factor, by session instead of git author.** watch.authors flags "bus factor 1" on nearly every folder, for example `workshop/research: Claude 100%`. Here the git author is always Max or Claude, so that flag carries no information. Counted by distinct sessions instead: 41 guard, check and start things; 11 were touched by only one session; the median is 3 sessions; the maximum is 18, loadout/guards/layout. The sample is also skewed: watch.authors and watch.age read the 40 biggest files, and the workshop row (350205 lines) is mostly workshop/archived (304994 lines).
   Evidence: `python -B watch_authors.py <repo>` prints `workshop: Max 88% of 350205  <- bus factor 1`.
   Status: FOUND. A session-trailer count would be the better "who knows what" for an AI-written repo. It was not wired, because that changes watch.authors' contract.

## Files changed
- loadout/kits/watch/watch/watch.churn/watch_churn.py: `reedited()`, `churned()`, relative-churn column, selftest cases
- loadout/kits/watch/watch/watch.retro/watch_retro.py: re-edited line and selftest case
- loadout/guards/layout/guard.py: `deny()` prefixes `REFUSED (layout): `, plus a selftest case

## Selftests
WATCH AGE OK, WATCH AUTHORS OK, WATCH CHURN OK, WATCH RETRO OK, WATCH REVERTS OK, WATCH RHYTHM OK, WATCH TIMELINE OK, `guard selftest: ok` (layout).
`verifyGHM.py` gate: benchGHM --selftests ok. The one gate failure is island_check on another band's tasks55/wonders.py. checkupGHM has 1 fault, "win order": the map is behind. My changes do not touch the install.py docstrings the map reads; other bands changed find/recall install files. surfaceGHM: `SURFACE HOLDS: 32 ghm commands`.
