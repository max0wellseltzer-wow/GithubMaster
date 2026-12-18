# Band: BENCH & PROOF (11 tasks, 2026-12-14)

All runs in the worktree `primordial`. Raw output was kept in /tmp/b55 (not in the repo).
`mutantsGHM.py` prints the caught share with its 95% interval since task 8.

1. **watch.churn mutants (the new re-edited section).** FOUND.
   - `python -B workshop/bench/mutantsGHM.py loadout/kits/watch/watch/watch.churn --sample 0`
   - First run: 84 sites, 50 caught (60%). In the re-edited lines, 3 of 11 mutants survived:
     `limit=10` -> `limit=11` (line 92), `n >= 2` -> `n > 2` (93), and `n >= 2` -> `n >= 3` (93).
     The cause: the fixture has 5 commits and hot.py is in 3 of them, so neither 2 nor 10 is ever on the edge.
   - The watch band then changed the file (`reedited()`). Rerun on the new file: 104 sites, 67 caught (64%).
     `>=` -> `>` and `2` -> `3` are now caught. One re-edited survivor is left: `def reedited(top, last=10, ...)`
     -> `last=11` (line 84). Also surviving: the binary-file guard in `churned()` (line 97,
     `part[0].isdigit()`: 4 mutants) and the "no changed files" branch (lines 109 to 110: 3 mutants).
     watch_churn.py was not edited here.

2. **claims.files mutants.** FOUND.
   - `python -B workshop/bench/mutantsGHM.py loadout/checks/claims/claims.files --sample 0`: 90 sites, 72 caught
     (80%), 18 survived.
   - Real holes:
     - Line 38: `role == "assistant"` -> `True` survives. No test gives a user message that claims a file.
     - Line 53: `deep and places` -> `True` or `or` survives, and lines 54 and 55: `places[-1]` -> `places[-2]`
       survives. The new `path:N` pointer code is only tested where the cwd and the checkout top are the same.
     - Line 68: `f.is_file()` -> `True` survives. A `dir:N` pointer to a folder is never tested.
     - Lines 48 and 67: the absolute-path branch is never tested.
   - Probably equivalent: the two sys.path lines (22, 14) and line 96 (`return None` -> `pass`).
   - claims.files is in loadout/checks, so I did not touch it (out of scope).

3. **Weakest-link grading (all pieces, 3 mutants each).** DONE.
   - `python -B workshop/bench/mutantsGHM.py --all --sample 3 --jobs 3 --budget 3000 --json all.json` took about 45 min.
   - 608 pieces: 586 scored, 1758 mutants, 1224 caught (70% pooled). Resampling pieces gives a 95% interval of
     67% to 72%. 230 pieces caught all 3 and 33 caught 0.
   - 22 pieces BASELINE FAIL in the copy. At least 10 of them fail because the copy holds only `loadout/`: 8 import
     benchGHM or armsGHM, and 2 read workshop/vaults. 5 more fail with FileNotFoundError on paths outside
     loadout. That is a blind spot (3.6% of pieces).
   - Three right out of three cannot rank pieces, because 33 tie at 0/3. So each 0/3 piece got 10 new mutants
     (seed 2; see task 9). The 10 weakest (held-out share of 10):

     | piece | seed 1 (3) | seed 2 (10) | all sites |
     |---|---|---|---|
     | checks/nap/nap.lock | 0/3 | 2/10 | |
     | kits/limit/cache/cache.order | 0/3 | 2/10 | 6/38 (16%) |
     | kits/test/flaky/flaky.vote | 0/3 | 2/10 | 25/73 (34%) |
     | kits/test/lift/lift.snapshot | 0/3 | 2/10 | 18/57 (32%) |
     | skills/vault/ask-owner-queue | 0/3 | 2/10 | |
     | skillsGHM.py | 0/3 | 2/10 | |
     | checks/nap/nap.blur | 0/3 | 3/10 | |
     | skills/meta/claude-md-diet | 0/3 | 3/10 | |
     | skills/setup/permission-rule-mirror | 0/3 | 3/10 | |
     | (9 pieces tie at 4/10: guard.canary, index.alias, index.minhash, reads.budget, budget.deck, watch.churn, optometristGHM.py, skill-rent, refusal-digest) | | | |

     `plugins` (2096 sites, a 42 s selftest) caught 0/3 and was not reseeded.

4. **Three weakest selftests strengthened.** FIXED. These are not in find, remember, watch or checks.
   Red means the mutant scan before the change. Green means the selftest passes on the real code and the mutant
   dies. Only selftest blocks were changed.
   - flaky.vote (`loadout/kits/test/flaky/flaky.vote/vote.py`): red 25/73 (34%), and the vote itself,
     `passes >= 2` -> `> 2`, survived. `main()` was never run. Green: `FLAKY.VOTE OK`, 63/73 (86%), and
     `>= 2` -> `> 2` is caught. The new test runs main() on claims that pass 3, 2, 1 and 0 of 3 runs, on a missing
     claim and on bad argv. It also covers a missing claims.md and a line with no `test=`.
     - Found on the way: selftest ended with `return _report(bad)`. A mutant in `_report` (`return 1 if bad
       else 0` -> `pass`) hid its own failure, because exit None is exit 0. The verdict now comes from the
       selftest itself.
     - 10 survivors are left. 4 are equivalent (`return ""` -> None, 600 -> 601), 5 are in install.py (no
       selftest), and 1 is a print.
   - cache.order (`loadout/kits/limit/cache/cache.order/cache_order.py`): red 6/38 (16%). `main()` was never
     run. Green: `cache.order OK`, 25/38 (66%). The new test checks the exact printed order with `--last 1`, a bad
     `--last` and no history. Left: install.py (6), sys.path (3), `return 0` after the no-history print
     (equivalent: the loop below prints nothing and returns 0), and default 30 -> 31 (equivalent with 3 starts).
   - lift.snapshot (`loadout/kits/test/lift/lift.snapshot/snap.py`): red 18/57 (32%). `main()` was never run.
     Green: `LIFT.SNAPSHOT OK`, 45/57 (79%). The new test runs save, then diff (FAILING and MISSING, exit 1), a
     clean diff (exit 0), a missing-only diff, and usage (exit 2), in a git sandbox with the fake runner. Left:
     install.py (7), sys.path (2), timeout 900 -> 901, and `argv[:1]` -> `argv[:2]` (2, equivalent for one-word
     commands).
   - Rerun: `python -B workshop/bench/mutantsGHM.py <piece> --sample 0`.

5. **Goodhart audit of the bench's metrics.** FOUND. One line each: how a piece could game the metric, and
   what stops it.
   - Exam RIGHT (exact match against a key): a piece could read the sheet. The sheet's folder and its `hide`
     pages are kept out of the copy (benchGHM exam). Nothing stops pieces tuned on the same questions that grade
     them, because only fractal's where-exam keeps half held out.
   - Cost, and price per RIGHT (yieldGHM): a piece could answer cheap and wrong, or stop early. A pick must keep
     its RIGHT share within FLOOR 0.10 of the baseline, and armsGHM counts a cheap WRONG as a loss.
   - `soup proven` (6+ runs beside bare, cheaper, at most 1 RIGHT point lost): it could be met on easy sheets or
     a lucky copy. Copies are only marked `[N copies]`, never refused (task 6).
   - rent RECEIPT/COSTS (leave-one-out): the two sides could come from different days or machines. These are
     marked STALE, not refused. Two Linux machines look the same.
   - retire `simplify` (SPRT): pooling old versions faked a SIMPLIFY (+3.10). Fixed 2026-12-13: it pairs on the
     newest pieces_sha and on the copy.
   - evolve bets (retention, net): a piece could hard-code the question it is bet on. `names_the_answer` catches
     only the literal question id, not a paraphrase. Before and after are not paired by copy (task 6).
   - soup `calibrate` (guesses inside their 80% band, Q20): a wider band always lands inside. It counts hits
     only, with no width penalty (no interval score), so the metric rewards vague guesses.
   - Mutant caught share (mutantsGHM): a selftest that checks bytes (a hash, a copy compared) catches 100%.
     Nothing stopped it until task 7. A piece can also move its logic into a shared file (hookkit), where no
     mutant is planted. Still open.
   - fractal where-exam held-out share: the odd/even split holds only by convention. Nothing stops tuning on
     the even lines.

6. **Are pooled repo copies reported or refused?** FOUND. Report only; nothing changed.
   - Rows carry `repo` (the copy's path).
   - Reported: yieldGHM marks `[N copies]` and `≠copy` (it never refuses), and nextGHM counts `copies` per arm.
   - Paired by copy: retireGHM `simplify` (it groups by repo).
   - benchGHM `--rent` only marks STALE when one side ran on a Windows path and the other on a POSIX one.
   - evolveGHM neither reports nor refuses: `versions()` groups by pieces_sha only, and `moved()` pools every
     copy. Measured on usage.txt (10,792 rows): 32 of 693 (sheet, arm, model, pieces_sha) cells pool 2+ copies.
     Of 112 consecutive version pairs that evolve compares, 22 ran on disjoint copies and 3 on overlapping but
     different copies. So 25 of 112 before/after verdicts mix the copy into the change.
   - Proposal for Max: evolve `diff` and `settle` should print the copies of each side, and refuse (or mark) a
     pair with no shared copy.

7. **The canary (a no-op mutant) in mutantsGHM.** FIXED.
   - Red: I added a fixture whose selftest only compares logic.py's sha256. The old code scored it
     `scored, 8 of 8 caught` (100%). The selftest line was
     `FAIL: a selftest that only hashes the file was scored`.
   - Green: before any mutant, `score()` adds a comment to every file of the piece and runs the selftest. If the
     selftest fails, the status is `canary fails: ... no score`. `--selftest` exits 0.
   - The canary costs one extra selftest run per piece.
   - Scan of every piece (baseline + canary, no mutants): 608 pieces, 587 canary pass, 0 canary fails, and 21 whose
     baseline fails in the copy. So no piece games the share today, and the 70% of task 3 stands. The guard is
     for the next piece.

8. **The bootstrap / Wilson confidence interval on every share.** FIXED.
   - `wilson(caught, tried)` prints a 95% interval beside the share: in `report()` it reads `(34%, 95% 24%-46%)`,
     and `table()` has a `95%` column.
   - Red: the selftest check `wilson(2, 3)` about (0.21, 0.94) failed against a stub. Green: it passes.
   - Why it matters: 2 of 3 caught is 21% to 94%. That is why the 3-per-piece table could not rank pieces (task 3).
   - The pooled 70% has a piece-bootstrap 95% interval of 67% to 72% (2000 resamples of 586 pieces).

9. **Held-out check of the weakest-link ranking.** FOUND. Pieces that scored 0/3 on seed 1 got 10 fresh mutants
   on seed 2, a different draw.
   - The 32 pieces (plugins left out) caught 139/320 = 43% held out, against 70% for all pieces. So the 0/3
     pieces really are weaker, but not empty: zero was mostly sample luck (regression to the mean).
   - memory.errors and spend.burn went from 0/3 to 8/10. A 0/3 row is not a verdict.
   - On all sites, the three I scanned in full read 16%, 34% and 32%, so the held-out 2/10 was about right.

10. **Lindy: do older pieces have stronger selftests?** FOUND: no clear effect.
    - Each piece's age is the first commit of its main file (`git log --follow`) against its seed-1 share.
    - 557 pieces, ages 0 to 30 days (median 1, because folder moves reset most dates). Spearman rho = +0.128.
    - The older half averages 0.71 and the younger half 0.67 (+0.044, permutation p = 0.09).
    - The repo is a month old and moves hide true ages, so this is weak evidence. Surviving pieces are also the
      only ones measured (survivorship).

11. **Equivalent mutants, and where survivors live.** FOUND.
    - I classed the 1758 mutants of the task 3 run by line.
      - sys.path setup lines: 164 planted, 93 survived (57%). That is 17% of all survivors, and almost all are
        equivalent (`[:1]` -> `[:2]` when there is one match).
      - install.py: 185 planted, 54 survived (29%).
      - print-only statements: 17 planted, 12 survived.
      - Logic lines: 73% caught.
    - So the honest share for logic is about 73%, not 70%, and a survivor list should be read with the sys.path
      lines set aside.
    - A second pattern: 45 of 850 selftest functions end with `return helper(...)` (`reply` 28, `report` 4). A
      mutant inside that helper can hide its own failure (shown live on flaky.vote, task 4).
    - Not changed in mutantsGHM: skipping sys.path lines would hide the rare real one. A person still judges
      equivalence.

Files changed: workshop/bench/mutantsGHM.py (canary, wilson, selftest fixtures);
loadout/kits/test/flaky/flaky.vote/vote.py, loadout/kits/limit/cache/cache.order/cache_order.py,
loadout/kits/test/lift/lift.snapshot/snap.py (selftest blocks only); this file.
