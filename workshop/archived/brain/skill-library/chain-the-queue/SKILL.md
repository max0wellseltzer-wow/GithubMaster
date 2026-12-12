---
name: chain-the-queue
description: When the remaining work waits on a long job (a cache build, a download), start the waiting steps as one automatic chain and keep building useful, tested code meanwhile, instead of replying "still waiting". Use when Max says "don't stop", "finish everything", or "move the queue around", and whenever a queue is gated by a running job.
---

# chain-the-queue

Max's feedback on 2026-10-11, repeated: "are you done with your tasks? if not do not stop the work", "move the que around so you
can still finish when the build is done", "there is useful code to make now". A status message is not progress.

1. **List the steps in cost order and mark which wait on the running job.** Cheap first; heavy and memory-hungry ones last; never two
   heavy jobs at once on this 3.9 GB PC (`python tools/jobs.py` gives the verdict).
2. **Put the gated steps in one chain that starts itself.** Pattern used today: a background command
   `until ls receipts/*<build receipt name>*.txt; do sleep 30; done; python tools/receipt.py <name> -- python tools/nightly.py --after-build`.
   `tools/nightly.py` runs the steps in order, stops at the first failure (except steps marked OPTIONAL that need an outside
   website), keeps a lock so two copies cannot run, and logs one JSON line per step. Add the step to the chain AND its test.
3. **Check the chain's assumptions before leaving it alone:** every step's command exists today, steps that read a table come after
   the step that repairs it, and nothing needs the other session's files. A chain that fails at step 1 after an hour is worse than none.
4. **Meanwhile build the next most useful thing**, with tests and planted bugs, commit and push each piece, and write what was
   built, not "waiting".
5. **Arm one watch on the step that matters** (a Monitor that fires when a log line appears), not one per progress tick.
6. **When the chain finishes, verify with numbers** (completeness proof, equality with the exact path, step durations from the log)
   before saying done, and update the ledger.
7. Estimates carry their basis ("at 36.8 stocks/min, about 2.7 h") and are corrected out loud when they turn out wrong.

## The tool (ships with this skill)
```python
from chain_runner import Step, preflight, run_chain, wait_for
steps = [Step("repair", [sys.executable, "repair.py"], writes=["table"]),
         Step("rank", [sys.executable, "rank.py"], reads=["table"]),
         Step("fetch", [sys.executable, "fetch.py"], optional=True)]   # needs an outside website
assert preflight(steps) == []          # step 3: every program exists, readers come after repairs
wait_for(lambda: any(Path("receipts").glob("*build*.txt")), timeout_s=4 * 3600)
run_chain(steps, log_path="chain.jsonl", lock_path="chain.lock")
```
`python chain_runner.py --selftest`

A portable stdlib version of the chain: runs steps in order, stops at the first non-optional failure, holds a lock
so two copies cannot run, and logs one JSON line per step. In Autotrade, `tools/nightly.py` remains the in-repo chain.

## A wait is not a turn end (2026-10-16)
Max sent "keep going, don't stop until all are done" 13 times between 2026-10-13 03:36 and 06:20, and "keep going, land
everything when forge passes" 4 times on 2026-10-15. Each time the turn had ended on "waiting for the check". The skill
covered the behaviour; nothing fired it.
- Trigger: whenever a turn is about to end while a check or job is still running, run this skill first. "Waiting for X"
  is never the last line of a turn while queued work exists.
- Arm the wait so it wakes you (long-job's waitline.py - run_in_background waiter or Monitor on `^CHECK_ALL (PASSED|FAILED)`),
  ask any NEEDS_MAX items in one batch (max-inbox), then take the next item from the queue.
- Say the ETA with its basis (long-job's check_eta.py), and chain the landing behind the verdict ("land everything when
  forge passes" is a chain: verdict line -> land-a-change), so the landing starts itself.
- End the turn only when the queue is empty or every remaining item is blocked on Max (finish-everything).
