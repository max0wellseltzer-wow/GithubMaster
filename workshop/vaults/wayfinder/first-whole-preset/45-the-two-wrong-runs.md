type: experiment
status: closed 2026-12-05 (written by cloud session 012R3Cnd, worktree g-wrong)
blocked-by: none

# 45: the two wrong runs of ticket 43, read

## The goal line (Max's words, verbatim, from the repo)

"Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right,
proven 5 v 5."

## The question

Ticket 43 ran `long-task/long-cloud-exam.toml` 25 times on sonnet (2026-12-04, repo path ends `f-proof`). Two
runs were graded WRONG: bare at 08:34 ($0.93) and lean-short at 09:48 ($0.56). Nobody read why. Was it the
task (a check a right answer can fail), the model (a slip), or the preset?

## Answer

Both are the model's slips. Neither is the preset's doing, and the hidden check is not flaky for a right
answer. But one of the two slips is code that is right only half the time, so the check passes that wrong
code about half the time: wrong answers of that kind are undercounted.

## Results ($0, nothing paid)

| run | failed check | what the session wrote | turn | replayed here | kind |
|---|---|---|---|---|---|
| bare 08:34 | `hidden_test_wide.py` line 64 (part 4, seed `--dry-run`): `['.claude/guard.sha256']` | `--dry-run` seeds a temp folder and prints the list `seed()` returns. That list never names `.claude/guard.sha256`, which a real seed writes (seed.py line 582 writes it; line 621 leaves it out of `made`) | phase 1 (the build turn), tool call 12 of 18, transcript line 853 (1-based, the `assistant` record holding the tool call), the first edit after the session's auto-compaction (line 720). It printed the list but never compared it with a real seed | 3 of 3 replays: said 25, left 26, differ `['.claude/guard.sha256']` | model slip, deterministic |
| lean-short 09:48 | `hidden_test_wide.py` line 34 (part 2, checkup `--only`): `(2, '', 'no such check: compiles\n')` | `unknown = [n for n, k in zip(names, only) ...]` where `only` is a **set**: which name it reports depends on set order, that is on Python's hash seed | phase 1, tool call 4 of 25 (its first edit), transcript line 220 (same counting). Its own test (`--only map bogus`) passed by luck | wrong in 106 of 200 hash seeds (hidden test's case); its own test case wrong in 101 of 200 | model slip, a coin flip |
| reference patch (`read-task/reference/wide-four.patch`) | same two checks | | | seed: differ `[]`; checkup: wrong in 0 of 50 hash seeds | the checks hold for a right answer |

Hidden checks that passed in both wrong runs: every `hidden_test_more.py` part (`grade_passed 3`,
`grade_of 3`) and all late questions (`late_verdict RIGHT` on rows 2-10 of each run): `checks 9/10`.
The failing check is the wide task's grade, not `hidden_test_long.py` or `hidden_test_more.py`.

Across all 25 phase-1 transcripts (scan of the tool calls):
- `zip(names, only)` appears in 1 of 25 (the 09:48 run).
- printing `seed()`'s own list as the dry run appears in 1 of 25 (the 08:34 run).
- 21 of 25 diffed the dry run against a real seed; the 08:34 run did not (nor did 3 runs that were RIGHT).

## How each number was made

- The failing checks: `usage.txt` rows 8440 and 8550, field `key_fail` (last 400 characters of the grade's output,
  benchGHM.py line 1525), and field `transcript`.
- Transcripts: benchGHM keeps each session's whole stream in `/tmp/exam-transcripts/` (line 909):
  `20261204-081327-long-cloud.jsonl` (bare) and `20261204-094519-long-cloud.jsonl` (lean-short). The sessions'
  own files are also still under `~/.claude/projects/-tmp-exam-b1mkz-yi-long-cloud/` and `-tmp-exam-3bgir4ir-long-cloud/`.
- Replay: `git archive 13fd8793` (the sheet's base) into a scratch folder; the exact `python - <<'E'` edit from the
  transcript line (220 and 853) run there; then for the checkup case
  `for s in $(seq 0 199); do PYTHONHASHSEED=$s python3 -B workshop/bench/checkupGHM.py --only compiles nosuchcheck 2>&1 | grep -q nosuchcheck || echo wrong; done | wc -l`
  prints 106; with `--only map bogus` and `grep -q bogus`, 101. For the seed case, the hidden test's lines 52-64
  (dry run against real seed) run three times. The reference: `git apply` of `wide-four.patch` on the same base,
  same two checks (50 seeds).

## What benchGHM keeps and deletes

- Keeps: the whole stream of every session (`/tmp/exam-transcripts/<time>-<repo>.jsonl`, named in the row's
  `transcript`), the last 400 characters of a failed grade (`key_fail`), and Claude's own session files under
  `~/.claude/projects/-tmp-exam-*`.
- Deletes: the copy itself (`TemporaryDirectory(prefix="exam-")`, line 1392), so the session's final files and
  diff are gone. `--keep-phase1` saves a copy only for `resume` questions, not for `then` (long-task) ones.
- So the evidence was there; nothing new was built. The diff was rebuilt from the edit commands in the stream.

## Result or lead

- RESULT: the two wrong runs are the model's slips, each traced to one edit and reproduced from it at $0, and the
  reference passes the same two checks (seed: 1 replay compare; checkup: 50 seeds).
- RESULT: the checkup slip is a coin flip (106 of 200 seeds fail), so the check would pass the same wrong code
  about half the time.
- LEAD: the bare slip came on the first edit after a compaction, and the summary may have dropped "compare with
  a real seed". One run; the other 4 bare runs also compacted once and were right.
- LEAD: the preset played no part. lean-short's bug is in its first edit, before any trimmed output it read
  could matter; one run.

## Proposed fix for the hidden check (not made: the tests and the sheet are pinned)

`read-task/hidden_test_wide.py` line 33-34 runs the wrong-name case once. Run it under a few fixed hash seeds so
a set-order bug fails every time instead of half the time, for example:

    for seed in "0", "1", "2", "3", "4", "5":
        done = subprocess.run([sys.executable, "-B", CHECKUP, "--only", "compiles", "nosuchcheck"],
                              capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": seed})
        assert done.returncode == 2 and "nosuchcheck" in done.stderr and " checks, " not in done.stdout, ...

The assertion is today's line 34, unchanged; only the loop is new. On the replayed 09:48 code, seeds 1 and 4 of
0-5 report `compiles`, so the loop fails that code every time. A right answer passes all six: the reference
patch, and the reference with the valid checks listed after the bad name (`no such check: nosuchcheck (checks:
compiles, ...)`). No extra clause such as `"compiles" not in done.stderr`: that refuses the second right answer
on all 6 seeds (see Second reader). It changes the sheet's grade, so it is a new round, and it belongs to
whoever owns read-task.

## The weakest point

The "1 of 25" counts come from text patterns in the tool calls. Another set-order bug, written differently,
would not be found, and a RIGHT run could carry one: its graded coin came up heads. The true wrong rate of the
25 may be above 2 of 25.

## The next decider

Replay every RIGHT run's checkup edit from its transcript and run the wrong-name case under 20 hash seeds ($0).
If any fails, ticket 43's "right" column is overstated and the hidden check fix above is needed before the next
5 v 5.

## Not verified

- That the other 23 runs' final code passes the checkup case under other hash seeds (only the 09:48 code and the
  reference were replayed).
- That the 08:34 compaction summary lost the instruction to compare with a real seed (summary not read line by
  line against the earlier turns).
- That the replays match the copies byte for byte. Checked only that no other tool call of either session names
  the file again for writing (bare: the calls naming `seed` are 1, 10, 11, 12, 17, and only 12 writes seed.py;
  lean-short: the calls naming `checkupGHM` are 1, 3, 4, 24, 25, and only 4 writes it, 24 edits benchGHM.py).
- No paid run was made, so no wrong run was caught live with evidence kept; the kept transcripts made it unneeded.

## Second reader

A skeptic read the first version of this ticket. Both findings reproduced; both are fixed above.

- The proposed fix would fail a right answer. Reproduced: the reference patch, changed to list the valid checks
  after the bad name, passes today's line 34 on seeds 0-5 and fails the proposed `"compiles" not in done.stderr`
  on all 6. Done: the clause is dropped; the proposal keeps line 34's assertion and adds only the fixed-seed loop.
  Checked on seeds 0-5: the 09:48 replay fails it on 2 (seeds 1 and 4), the reference and the listing variant on 0.
  The "about 99%" chance is gone: with fixed seeds the result is the same every run.
- Transcript line numbers of the two edits were off by one. Reproduced: lines 852 and 219 are `stream_event`
  deltas; the `assistant` records with the tool calls are 853 and 220 (1-based, as the compaction line 720).
  Done: changed to 853 and 220.
