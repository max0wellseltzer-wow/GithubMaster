# Wave 34: loops, leases, dead letters and reconciling

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 331 `loop.stride`
- bred: `loop.cycle` x `watch.rhythm`, mediant (cycle sees an exact repeat; rhythm sees the usual pace; the child sees a repeat at a pace that is too fast)
- asks: is this loop spinning faster than normal work?
- runs: PostToolUse, matcher `Edit|Bash`; keeps the last 10 stamps; 5 calls in under 20 s on the same path gives one line.
- costs: 0 at start; under 80 bytes when it fires.
- rests on: `loop.cycle`, `watch.rhythm`.
- floor: silent on a normal session (0 lines on 20 logs).
- dies if: it misses a planted spin of 6 edits in 15 s, or fires on over 1 of 20 normal logs.

### 332 `loop.fuse`
- bred: `loop.cycle` x `breaker.trip`, symbiogenesis (the loop detector gets the breaker's power to stop, not just to say)
- asks: after how many repeats should the call be refused?
- runs: PreToolUse, matcher `Bash|Edit`; the 3rd identical call in a row prints the cycle line, the 6th exits 2 with the reason; reset by any different call.
- costs: 0 at start; one counter read per call.
- rests on: `loop.cycle`, `breaker.trip`.
- floor: never blocks a call that is not a 6th repeat (0 of 100).
- dies if: it blocks a legitimate repeat (a poll with changing output) on over 1 of 20 logs.

### 333 `dlq.park`
- bred: `breaker.trip` x `[found] DLQ/replay skill`, graft (trip refuses the call; the child also parks it, so it is not lost)
- asks: which refused or failed calls still need doing?
- runs: PostToolUse failure and the breaker's refusals append `{time, tool, input}` to `scratch/dlq.jsonl`; `dlq.py list|drop N` prints and clears. Capped at 50 lines.
- costs: 0 at start; disk only.
- rests on: `breaker.trip`; brain skill on dead letters.
- floor: file never over 50 lines; hook adds under 20 ms.
- dies if: Max does not use `list` once in 10 sessions with refusals.

### 334 `lease.hold`
- bred: `watch.authors` x `[found] bounded-polling/durable-queue skill`, crossover (authors shows who else touched a file; the child lets a session claim it for a time)
- asks: is another session working on this file right now?
- runs: PreToolUse, matcher `Edit|Write`; writes `scratch/lease/<sha of path>` with session id and expiry (15 min); if a live lease from another session exists it warns with the owner.
- costs: 0 at start; one small file per edited path.
- rests on: `watch.authors`; brain skills on queues and leases.
- floor: no warning for a solo session (0 of 50 edits).
- dies if: two sessions in a test both edit the same file with no warning.

### 335 `watch.flaky`
- bred: `watch.reverts` x `reliability-engineer`, crossover (reverts shows undone work; the child shows a check whose answer flips on the same commit)
- asks: which check passes and fails on the same tree?
- runs: PostToolUse, matcher `Bash`; for commands matching `pytest|selftest|make test`, records (command, HEAD, tree hash, exit); two exits for one tree hash gives one line.
- costs: 0 at start; under 100 bytes when it fires.
- rests on: `watch.reverts`; brain skill `reliability-engineer`.
- floor: silent on a deterministic check (0 of 50).
- dies if: a planted flaky test goes unflagged after 4 runs.

### 336 `backoff.poll`
- bred: `backoff-retry` x `loop.cycle`, hybrid (bounded polling: the child refuses a `sleep` loop with no cap and hands back a capped one)
- asks: does this wait loop have a limit?
- runs: PreToolUse, matcher `Bash`; pattern `while true|until .*; do .*sleep` with no counter or `timeout`; exits 2 and shows a capped form with doubling sleeps and a total budget.
- costs: 0 at start; one regex per Bash call.
- rests on: brain skill `backoff-retry`; `loop.cycle`.
- floor: never blocks a command with `timeout` or a counter (0 of 30).
- dies if: it misses 3 of 10 planted unbounded loops.

### 337 `dog.beat`
- bred: `watch.age` x `rot-watch-runbook-from-classes`, crossover (age gives a file's age; the child gives each scratch file a "must refresh within" and names the ones past it)
- asks: which state files are older than they promise?
- runs: SessionStart; reads `scratch/*.json` and `*.md` heads that carry `ttl: <hours>`; lists the expired, at most 5 lines.
- costs: under 250 bytes at start, 0 when none expired.
- rests on: `watch.age`; brain skill `rot-watch-runbook-from-classes`.
- floor: 0 bytes when all files are fresh.
- dies if: it lists a file Max still trusts on over 2 of 10 starts.

### 338 `quorum.names`
- bred: `watch.churn` x `reliability-engineer`, heterosis (churn finds busy files; the child asks three cheap finders, `grep`, `ast` and `git ls-files`, and trusts a name only if two agree)
- asks: does this function or path named in a reply really exist?
- runs: script `names.py <name>...`; prints `ok (3/3)`, `ok (2/3)` or `NOT FOUND` for each. Stdlib only.
- costs: 0 at start; on demand.
- rests on: `watch.churn`; brain skill `reliability-engineer`.
- floor: no wrong "NOT FOUND" on 50 names that exist.
- dies if: plain `grep -r` gives the same answers on 50 names.

### 339 `watch.drop`
- bred: `watch.todos` x `[found] reconciliation skill`, crossover (todos lists open items; the child compares them with what git shows was done)
- asks: which open todo is already done in the diff, and which done todo left no trace?
- runs: Stop; reads TODO lines in changed files and the todo file; matches ids and words with the diff; prints at most 5 lines.
- costs: 0 at start; one diff read at Stop.
- rests on: `watch.todos`; brain skill on reconciliation.
- floor: silent when todos and diff agree (0 lines on 20 tasks).
- dies if: over 1 of 5 of its lines is wrong on 20 tasks.

### 340 `watch.restart`
- bred: `watch.retro` x `backoff-retry`, mediant (retro reads what went wrong after; the child counts restarts of the same task and slows the next try)
- asks: how many times has this task been started over?
- runs: SessionStart; hashes the first prompt's first 12 words into `scratch/starts.json`; on the 3rd start of the same hash it prints `third start: change the approach, not the attempt`.
- costs: 0 at start; under 90 bytes on a 3rd start.
- rests on: `watch.retro`; brain skill `backoff-retry`.
- floor: silent on a task's first and second start.
- dies if: it fires on tasks Max rewrote on purpose in over 1 of 10.

## Culled in waves 33-34
| candidate | parents x operator | why culled |
|---|---|---|
| retry.jitter | backoff-retry x watch.rhythm, mediant | depression: a hook cannot sleep; thinner than backoff-retry |
| breaker.scope | breaker.trip x ledger.run, crossover | sterile: breaker.trip with a path filter |
| breaker.window | breaker.trip x watch.rhythm, mediant | duplicate of breaker.hyst |
| dog.heartbeat | watch.since x loop.cycle, crossover | duplicate of dog.stall |
| dog.deadline | watch.age x backoff-retry, graft | not buildable: needs a running timer, no hook fires while idle |
| quorum.edits | watch.authors x reliability-engineer, heterosis | duplicate of quorum.done |
| quorum.models | reliability-engineer x approval-drift-watch, reassortment | not buildable: needs more than one model call |
| ckpt.diff | watch.timeline x ckpt.mark, mediant | sterile: ckpt.mark with a diff attached |
| idem.replay | idem.key x dlq.park, symbiogenesis | depression: replay needs the tool, not a hook |
| watch.mood2 | watch.mood x watch.retro, crossover | mimicry: borrows names, adds nothing |
| watch.trend | watch.churn x watch.rhythm, mediant | sterile: one parent lightly edited |
| loop.cadence | loop.cycle x watch.since, mediant | duplicate of loop.stride |
| lease.queue | lease.hold x dlq.park, graft | not buildable: a durable queue needs a daemon |
| watch.slo | reliability-engineer x watch.age, crossover | depression: error budget needs a traffic count we lack |
| breaker.cdn | Vercel circuit-breaker skill x breaker.trip, graft | not buildable: needs network and a deployment |
| watch.tide | tidal-forecasting skill x watch.rhythm, far cross | depression: no tide data in a repo |
| ckpt.dna | molecular-biology skill x ckpt.mark, far cross | mimicry: borrows names only |
| loop.orbit | orbital-mechanics skill x loop.cycle, far cross | mimicry: borrows names only |

Survival: 20 of 38 candidates (53%).
