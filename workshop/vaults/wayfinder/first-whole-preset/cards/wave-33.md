# Wave 33: breakers, retries, watchdogs and checkpoints

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 321 `breaker.half`
- bred: `breaker.trip` x `backoff-retry`, graft (trip alone stays open until a human resets it; the child lets one probe through after a cool-down, so it recovers without a human)
- asks: may the tripped tool try once more yet?
- runs: PreToolUse, matcher `Bash`; reads `scratch/breaker.json` (tool, trip time, fail count); after the cool-down (doubling each trip, cap 20 min) it allows one call and writes the result back.
- costs: 0 at start; one small JSON read per Bash call.
- rests on: `breaker.trip`; brain skill `backoff-retry`.
- floor: no extra blocked calls on a task where nothing fails (0 of 50).
- dies if: on a replayed failure log it lets through more than 1 probe per cool-down, or a human reset is still needed in over 1 of 10 trips.

### 322 `breaker.hyst`
- bred: `breaker.trip` x `integrated-circuit-designer`, crossover (borrows the Schmitt trigger: trip at 3 fails, reset only after 2 passes in a row, so one lucky pass does not close the breaker)
- asks: is a single pass enough to trust the tool again?
- runs: PostToolUse, matcher `Bash`; keeps a pass/fail run length per command family in `scratch/hyst.json`; sets the breaker state only on the two thresholds.
- costs: 0 at start; one file write per Bash call.
- rests on: `breaker.trip`; brain skill `integrated-circuit-designer`.
- floor: trips on the same 3-fail run as `breaker.trip` (same count on 20 logs).
- dies if: on a log of flapping tests it flips state as often as plain `breaker.trip` (no fewer flips).

### 323 `retry.cap`
- bred: `loop.cycle` x `backoff-retry`, mediant (loop.cycle says "same call again"; backoff says "wait longer each time"; the child says how many tries remain and how long to wait)
- asks: how many more times should this same command be tried?
- runs: PostToolUse, matcher `Bash`; when the same command fails again it adds one line: `try 3 of 5, wait 8s or change the input`. Counter in `scratch/retry.json`.
- costs: 0 at start; about 60 bytes on a repeat failure only.
- rests on: `loop.cycle`; brain skill `backoff-retry`.
- floor: silent on a command that passes the first time (0 lines on 50 runs).
- dies if: the same command is still tried more than 5 times on a replayed stuck session.

### 324 `dog.stall`
- bred: `watch.since` x `reliability-engineer`, crossover (since says how long ago; the watchdog idea adds a limit and an action)
- asks: has the last tool call been running or silent too long?
- runs: UserPromptSubmit; compares now with the last PostToolUse stamp in `scratch/last_tool.txt`; over N minutes (default 10) it adds one line naming the last tool.
- costs: 0 at start; under 100 bytes when it fires.
- rests on: `watch.since`; brain skill `reliability-engineer` (watchdog timer).
- floor: no line when the gap is under N (0 false lines on 30 prompts).
- dies if: it fires on over 1 of 10 normal prompts.

### 325 `idem.key`
- bred: `loop.cycle` x `[found] idempotency/checkpoint/DLQ skill`, crossover (loop.cycle spots a repeat by text; the child spots a repeat of an effect by key)
- asks: would this command change anything that the last identical run did not already change?
- runs: PreToolUse, matcher `Bash`; key = SHA-256 of command + cwd + `git rev-parse HEAD` + `git status --porcelain`; if the key was seen and the tree is unchanged, it warns once: `same call, same tree, same result`.
- costs: 0 at start; one git call per Bash call.
- rests on: `loop.cycle`; brain skills for idempotency keys.
- floor: never warns on a first call (0 of 50).
- dies if: on 20 replayed sessions it warns where the tree really changed (over 1 false warning).

### 326 `quorum.done`
- bred: `watch.todos` x `reliability-engineer`, heterosis (todos is one signal; quorum asks for two of three before "done" is let stand)
- asks: do at least 2 of 3 independent signals agree the work is done?
- runs: Stop; the signals are: no open todo, `git diff` non-empty and compiling (`py_compile` on changed `.py`), and a test or selftest file touched. Fewer than 2 gives one line naming the missing ones.
- costs: 0 at start; one git call and a few compiles at Stop.
- rests on: `watch.todos`; brain skill `reliability-engineer` (quorum).
- floor: never blocks a read-only session (0 of 20).
- dies if: it disagrees with Max's own "done" on over 3 of 20 finished tasks.

### 327 `ckpt.mark`
- bred: `watch.timeline` x `[found] checkpoint skill`, graft (timeline lists events; the child writes the few lines needed to resume)
- asks: what must survive a compaction or a crash?
- runs: PreCompact and Stop; writes `scratch/ckpt.md` (at most 40 lines: branch, changed files, open todos, last 3 commands).
- costs: 0 at start; disk only.
- rests on: `watch.timeline`; brain skill on checkpoints.
- floor: file under 2 KB on every run.
- dies if: after a compaction the next session still asks Max for facts the file held (over 2 of 10).

### 328 `ckpt.resume`
- bred: `ckpt.mark` x `watch.since`, mediant (reads the mark and says how old it is)
- asks: where did I stop, and is that still true?
- runs: SessionStart; reads `scratch/ckpt.md`, drops lines whose files changed since, prints the rest plus the age, at most 300 bytes.
- costs: up to 300 bytes at start.
- rests on: `ckpt.mark`, `watch.since`.
- floor: prints nothing when there is no mark (0 bytes).
- dies if: it prints a stale fact as current on over 1 of 10 resumes.

### 329 `watch.silence`
- bred: `watch.rhythm` x `rot-watch-runbook-from-classes`, crossover (rhythm sees the usual beat; the child flags a beat that stopped, per class)
- asks: which file or class that changes every few days has gone quiet?
- runs: script `silence.py` over `git log --name-only`; per path, gap now against its median gap; lists paths over 4 times median. Prints at most 10 lines.
- costs: 0 at start; run on demand.
- rests on: `watch.rhythm`; brain skill `rot-watch-runbook-from-classes`.
- floor: finishes under 2 s on this repo.
- dies if: the top 10 holds under 5 paths Max calls truly stale on a sample of 20.

### 330 `watch.yes`
- bred: `watch.mood` x `approval-drift-watch`, crossover (mood reads tone; the child counts how often a Stop check passes over time)
- asks: is the done-check getting easier to pass?
- runs: Stop; appends pass or fail of the existing checks to `scratch/yes.jsonl`; `watch.yes.py` prints the pass rate per 20 runs and warns if it rose over 15 points with no change in the checks.
- costs: 0 at start; one line appended per Stop.
- rests on: `watch.mood`; brain skill `approval-drift-watch`.
- floor: adds under 20 ms per Stop.
- dies if: on a replayed log with a planted loosening it misses the rise.
