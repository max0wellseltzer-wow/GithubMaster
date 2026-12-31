# bench-buyer, 2026-12-31: cut off at 81 minutes, the work not in master yet

Written on 2026-12-31 from the run's log (Actions run 52905014510), by the session that looked at why the job failed. The agent's own report and
changes were refused at its last commit and are only in that run's artifact `agent-bench-buyer` (`bench-buyer-uncommitted.diff`, kept until 2027-01-30).
When they land, they replace this page.

| target | at the end |
|---|---|
| bench.missing <= 2 | 7 (11 at the start) |
| vows.owed <= 1 | 3 |
| bench.unstamped <= 2 | 13 |

$0.17 of bench runs; what the model cost is not known, because the session never closed.

**Why it stopped:** Claude Code itself was ended by a signal (exit 143) five seconds after a `timeout ...` command. Nothing in the log says who
sent it. Seven minutes earlier the agent had stopped two of its own bench runs with `pkill -f "benchGHM.py --exam ..."`.
Stop a run by the process id it was started with: `pkill -f` also hits every other program whose command line holds those words.

**Why nothing landed:** the exam's made-up repo was left behind in `heldout/` and the twin check refused it (the makers now build it in `scratch/`,
#669), and the moments table failed as it did for skill-tuner (#664).

**For the next run:** apply the diff first: the rows it paid for are in it. `run.long` and the `long-job` exam were what it was on when it was cut off.
