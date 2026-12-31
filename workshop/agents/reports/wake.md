# wake, 2026-12-31: three of four targets met, the work not in master yet

Written on 2026-12-31 from the run's log (Actions run 52905014510), by the session that looked at why the job failed. The agent's own report and
changes were refused at its last commit and are only in that run's artifact `agent-wake` (`wake-uncommitted.diff`, kept until 2027-01-30).
When they land, they replace this page.

| target | at the end |
|---|---|
| ladder.p3plus >= 75 | **152** (rungs P0 63, P1 20, P2 114, P3 144, P4 4, P5 4), holds |
| ladder.no_selftest <= 1 | 0, holds |
| verify.failed == 0 | 0, holds |
| pieces.unreachable <= 3 | 5, waits on Max retiring three |

343 turns, $19.71 of model and $3.22 of bench runs.

**How it got there, as far as the log shows:** `workshop/bench/liveGHM.py all` puts pieces in real headless sessions; rung P3 went from 13
pieces to 144 for $3.22. That is the cheap way up from P2, not an `x+<piece>` exam arm for each. It changed `liveGHM.py` on the way.

**Why nothing landed:** the agent may not commit, and the save step's gate refused the change over one line: its report named
`workshop/bench/STACKS.md`, which the pocket leaves out. The pocket now leaves out `workshop/agents/` too, and refused work is kept on the branch.

**For the next run:** apply the diff first. The $3.22 of rows is in it: do not buy them again.
