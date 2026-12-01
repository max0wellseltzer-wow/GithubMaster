# Wave 28: work done when nobody waits (Stop, SessionEnd, idle)

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 271 `nap.gitgc`
- bred: `sleep.runner` x `idle-load-sweeper`, mediant (idle time plus idle memory: do repo upkeep only when both are free)
- asks: can repo upkeep run now without slowing anything?
- runs: SessionEnd hook: if free RAM from `/proc/meminfo` is above 30% and `git count-objects -v` shows over 500 loose objects, runs `git maintenance run --auto` detached.
- costs: 0 at start; one hook run.
- rests on: `sleep.runner`; brain `idle-load-sweeper`.
- floor: `git status` time on the repo no worse after (ms, 10 runs).
- dies if: loose objects stay under 500 in every session.

### 272 `nap.blur`
- bred: `watch.rhythm` x `bokeh`, far crossover (bokeh partials out other columns; the child partials out turn length before relating hour of day to errors)
- asks: does the hour of day matter once turn length is held fixed?
- runs: script `blur.py`: reads per-turn rows from transcripts (hour, tool count, errors), prints raw and partial correlation of hour with errors. Run by hand, or by SessionEnd to append to `scratch/nap/blur.csv`.
- costs: 0 at start.
- rests on: `watch.rhythm`; brain `bokeh`.
- floor: partial correlation reproduced by `statistics.correlation` within 0.001.
- dies if: the raw and partial values differ by under 0.05 on 200 turns.

### 273 `dawn.age`
- bred: `sleep.handoff` x `graveyard-open-item-idle-days`, crossover (handoff text plus an age in days)
- asks: how old is the handoff I am about to trust?
- runs: SessionStart hook: reads handoff mtime, prints `handoff 3 days old` and, past 7 days, drops the body and prints only the age.
- costs: at most 40 bytes at start; less than the handoff when stale.
- rests on: `sleep.handoff`; brain `graveyard-open-item-idle-days`.
- floor: fresh handoffs print unchanged (byte equal).
- dies if: stale handoffs prove as useful as fresh ones on a resume task.

### 274 `dawn.verify`
- bred: `sleep.handoff` x `claims.tests`, conjugation (the handoff hands its claims to the checker; the checker returns which are dead)
- asks: which claims in the handoff are no longer true?
- runs: SessionStart hook: finds file paths and 7-40 hex shas in the handoff, tests each with `os.path.exists` and `git cat-file -e`, strikes dead ones with `[gone]`.
- costs: about 60 bytes at start.
- rests on: `sleep.handoff`, `claims.tests`.
- floor: a live path is never struck (0 in 100).
- dies if: fewer than 1 in 20 handoffs holds a dead reference.

### 275 `nap.lock`
- bred: `sleep.runner` x `breaker.trip`, symbiogenesis (the runner starts jobs; the breaker refuses after failures; the child refuses a second job while one lives)
- asks: can two background jobs overlap?
- runs: script `lock.py acquire|release NAME`: writes a pid file in `scratch/nap/`; acquire fails if the pid is alive in `/proc`, clears it if dead. Hooks call it before any detached job.
- costs: 0 at start.
- rests on: `sleep.runner`, `breaker.trip`.
- floor: no job lost after a crash (stale pid cleared in 20 of 20 kills).
- dies if: jobs never overlap in the current runner anyway.

### 276 `dusk.rotate`
- bred: `sleep.fold` x `bigwrite.cap`, heterosis (fold shrinks memory; the cap bounds one write; the child bounds the whole scratch/dusk folder)
- asks: do the sleep files grow without limit?
- runs: SessionEnd hook: keeps the newest 20 files and 200 KB in each of `scratch/dusk` and `scratch/nap`, deletes older, writes one line to `rotate.log`.
- costs: 0 at start.
- rests on: `sleep.fold`, `bigwrite.cap`.
- floor: newest file never deleted (0 in 100 runs).
- dies if: the folders stay under 200 KB with no hook.

### 277 `dusk.exitkind`
- bred: `keep-going-latency` x `sleep.handoff`, crossover (the skill reads how a turn ended; the child reads how the session ended)
- asks: was this a clear, a logout or a crash, and does a handoff matter?
- runs: SessionEnd hook reads `reason` from stdin JSON; on `clear` writes a full handoff, on `logout` a short one, on other values only the dirty list. Appends the reason to `exits.csv`.
- costs: 0 at start.
- rests on: brain `keep-going-latency`; `sleep.handoff`.
- floor: handoff bytes written drop at least 30% over 20 sessions.
- dies if: the next session reads long and short handoffs equally well.

### 278 `nap.stale`
- bred: `sleep.cards` x `graveyard-open-item-idle-days`, grafting (the skill counts idle days of open items; the child counts them for cards)
- asks: which cards have gone untouched?
- runs: script `stale.py --days 30`: for each card file, runs `git log -1 --format=%ct -- path` and lists those older than N days with their days idle. SessionEnd may run it.
- costs: 0 at start.
- rests on: `sleep.cards`; brain `graveyard-open-item-idle-days`.
- floor: every listed card truly has no commit in N days (0 wrong in 50).
- dies if: every card has been touched in the last 30 days.

### 279 `nap.timings`
- bred: `sleep.runner` x `idle-load-sweeper`, crossover (two samples a few seconds apart, applied to hooks)
- asks: how many milliseconds does each of my hooks cost?
- runs: script `timings.py`: reads `.claude/settings.json`, runs each hook command with a sample stdin 5 times, prints median ms and a start-byte count per event; also run by SessionEnd to append to `timings.csv`.
- costs: 0 at start.
- rests on: `sleep.runner`; brain `idle-load-sweeper`.
- floor: the hook runs with no side effects (dry sample stdin; 0 files changed).
- dies if: every hook is under 20 ms.

### 280 `nap.outside`
- bred: `index.changed` x `sleep.preanswer`, mediant (the table of hashes plus the idle time to refresh it)
- asks: did any file change outside the session while it idled?
- runs: Stop hook records mtime and size of tracked files in `scratch/nap/mt.json`; UserPromptSubmit compares and prints at most 5 changed paths once.
- costs: 0 when unchanged; at most 200 bytes.
- rests on: `index.changed`, `sleep.preanswer`.
- floor: no false report after the session's own edits (0 in 50 turns).
- dies if: `reads.fence` already blocks reads of changed files.

## Culled in waves 27-28
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| nap.syntax | sleep.runner x tests.syntax, crossover | duplicate of tests.syntax |
| nap.prefetch | sleep.preanswer x tests.prefetch, crossover | duplicate of tests.prefetch |
| dusk.prompts | sleep.handoff x prompts.log, grafting | duplicate of prompts.log |
| dusk.errors | sleep.fold x memory.errors, crossover | duplicate of memory.errors |
| dusk.sweep | sleep.rent x sweep.project, crossover | sterile: sweep.project lightly edited |
| dawn.since | sleep.handoff x watch.since, mediant | duplicate of watch.since |
| nap.cachewarm | sleep.runner x cache.keep, symbiogenesis | duplicate of cache.keep |
| nap.bigfiles | sleep.index x bigwrite.cap, crossover | duplicate of bigwrite.cap |
| nap.dupes | sleep.runner x dupes.clones, crossover | duplicate of dupes.clones |
| nap.compact | sleep.fold x compact.base, pollination | not buildable: needs a model call |
| nap.dream | sleep.fold x memory.tiers, crossover | not buildable: summarising needs a model |
| nap.pairs | sleep.index x coupling.git, grafting | duplicate of coupling.git |
| dusk.cost | sleep.rent x budget.bill, mediant | depression: thinner than budget.bill |
| nap.todos | sleep.cards x watch.todos, crossover | duplicate of watch.todos |
| nap.bgagents | sleep.runner x background-agents skill, grafting | not buildable: needs the agent runtime |
| nap.worker | sleep.runner x background-worker-creator, crossover | mimicry: borrows the name only |
| dusk.rename | sleep.cards x tombstone.names, mediant | sterile: tombstone.names edited |
| nap.slow | sleep.brief x idle-load-sweeper, mediant | depression: no named measure beats the sweeper |
| nap.web | sleep.index x archive-restore-web, crossover | not buildable: needs a network graph store |
| dusk.stash | sleep.handoff x undo.edit, grafting | sterile: undo.edit lightly edited |

Survival: 20 of 40 candidates (50%).
