# bench-buyer, 2026-12-31: cut off at 81 minutes, what it had is in master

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
