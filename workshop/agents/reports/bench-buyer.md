# bench-buyer, 2027-01-01: stopped when the API key ran out of credit, what it bought is in master

Written on 2027-01-01 from the run's log, its receipt and its rows, by the session that started it (Actions run 53062572883, 00:53 to 04:59 UTC).
The session ended with "Credit balance is too low" before it wrote a page of its own.

| target | before | at the end |
|---|---|---|
| bench.missing <= 2 | 9 | 7 |
| vows.owed <= 1 | 4 | 2 |
| bench.unstamped <= 2 | 13 | 13 |

**What it cost:** $4.88 for the session. The receipt says $26.87 of bench runs, and that is too high: its spend book charged every step of a
resumed session with the whole session's cost so far. The rows that were kept add up to $3.26. So the run cost about $8, and $31.75 at the very most.

**What came of it:**
- Recall sheet (haiku): keel 23 of 23 answers right at $0.0027 each, bone-ledger 8 of 8 at $0.0011, bare 20 of 20 at $0.0032. One question is left
  out for all of them, `where-rule-names` ([void-4] in `receiptsGHM.py`): keel's own folder holds a copy of the file it asks for, and the key
  takes only the original. Keel's two misses were both there. Counted, they would put keel 1.3 points under bare, past the 1 that
  `soupGHM.py proven` allows; the answers were not kept, so nobody can grade them again. The question names the original now, and keel
  owes it a fresh run.
- Hard sheet (haiku, 15 steps a session): keel 14, 13 and 14 of 15 in three whole sessions ($0.16 each); bone-ledger 15, 13, 14 and 14 in four
  ($0.13 each). Too few for a verdict: 3 and 2 more are owed.
- `skills.forced` and `skills.lang` with sutra: 25 of 25 right like bare, at the same price. Short questions only. Kept in their `install.py`.
- Three faults of the bench, mended: the recall sheet's keys also found GHM's own copies under `.claude/`; a row with no price stopped `armsGHM`;
  a question with no key stopped the exam.

**What is no result:**
- 59 steps and the last two steps of two hard sessions, after the credit was gone. Their rows say `api_error`. `crownGHM` read such a cut session
  as a loss; it leaves it out now.
- The one long-cloud session (keel, sonnet, $1.42): its tenth step never began. Seven SWE tries never began either (0 seconds, $0); their rows are
  left out here, because `swe_arms.py` would have taken them as done. Most likely all eight were turned away by the spend book, which held $5 for
  each of the runs going on side by side. It waits for a share now, and a run that cannot be paid for writes no row.

**For the next run:** the rows still to buy are what `crownGHM.py missing keel` prints. The key needs credit first.

## The run before it, 2026-12-31: cut off at 81 minutes

Written on 2026-12-31 from the run's log and its saved changes, by the session that looked at why the job failed (Actions run 52905014510).

| target | at the end |
|---|---|
| bench.missing <= 2 | 7 (11 at the start) |
| vows.owed <= 1 | 3 |
| bench.unstamped <= 2 | 13 |

$0.17 of bench runs; what the model cost is not known, because the session never closed.

**Why it stopped:** Claude Code itself was ended by a signal (exit 143) five seconds after a `timeout ...` command. Nothing in the log says who
sent it. Seven minutes earlier the agent had stopped two of its own bench runs with `pkill -f "benchGHM.py --exam ..."`.
Stop a run by the process id it was started with: `pkill -f` also hits every other program whose command line holds those words.

**What came of it, in master:**
- `apex-reader` as a helper (haiku, 5 runs an arm, against general-purpose): finding a definition 5/5 against 5/5; counting 99 files 3/5 against
  1/5; the whole session cost 0.71x. Neither is safe for a count. Kept in `subagents.lean/install.py`.
- `packet.handbrief` and `packet.state` after a /clear bring back 0 of 20 facts read, in 3 seeds each; the control 20 of 20. Kept in `compact.probe/install.py`.
- 5 rows of the hard sheet and 7 SWE rows, in the `rows` files beside those scripts. The SWE and held-out scripts run from any folder now.
- Two new exam sheets in `workshop/vaults/wayfinder/first-whole-preset/`: `helper-exam.toml` (a helper against general-purpose) and
  `long-job-exam.toml` with its hidden test. Written again from the run's own log.
- **Lost:** 41 usage rows, 15 exam rows ($0.17) and 6 SWE rows of the newer Sonnet. That day's save step kept a plain diff, which leaves
  new files out. What the first two said is in the two lines above.

**For the next run:** `run.long` and the `long-job` exam were what it was on when it was cut off.
