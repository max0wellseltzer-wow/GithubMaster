# Wave 27: work done when nobody waits (Stop, SessionEnd, idle)

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 261 `dusk.dirty`
- bred: `sleep.handoff` x `precommit-bundle`, crossover (handoff says what was done; the gate half lists exactly which files are dirty, so the child names unsaved work that neither names alone)
- asks: which files were left uncommitted when the session ended?
- runs: SessionEnd hook, no matcher: runs `git status --porcelain`, writes `scratch/dusk/dirty.txt` (path, state, size). Next SessionStart reads one line: the count and the three largest.
- costs: about 80 bytes at start, one hook run a session.
- rests on: `sleep.handoff`; brain `precommit-bundle`.
- floor: handoff text no longer than today's; dirty list matches `git status` on 20 trees.
- dies if: a fresh session finds the dirty files as fast with `git status` and the handoff alone.

### 262 `dusk.promises`
- bred: `sleep.handoff` x `decide.log`, crossover (decide.log keeps what was chosen; handoff keeps state; the child keeps what the assistant said it would do next)
- asks: what did the last turn promise to do that is not done?
- runs: Stop hook, no matcher: reads the last assistant message from `transcript_path`, keeps lines with `I will`, `next I'll`, `still need to`; appends to `scratch/dusk/promises.txt`. SessionStart prints at most 3.
- costs: at most 300 bytes at start, one hook run a turn.
- rests on: `sleep.handoff`, `decide.log`.
- floor: no false carry-over: promises done in the transcript are dropped (0 in 30 hand-checked).
- dies if: half of the shown promises are already done or never needed.

### 263 `dusk.branch`
- bred: `sleep.handoff` x `graveyard-open-item-idle-days`, mediant (handoff = what; the idle-days skill = how long; the child = which branch and sha it ended on, and how long ago)
- asks: did the repo move while the session slept?
- runs: SessionEnd writes branch and HEAD sha to `scratch/dusk/head.txt`. SessionStart compares with `git rev-parse` and prints one line only if they differ, with commit count and age in days.
- costs: 0 when unchanged; about 100 bytes when moved.
- rests on: `sleep.handoff`; brain `graveyard-open-item-idle-days`.
- floor: silent on an unmoved repo (0 bytes in 20 trials).
- dies if: commits by others are missed in 1 of 20 moved trials.

### 264 `dusk.leaks`
- bred: `orphans.unref` x `idle-load-sweeper`, pollination (the sweeper's two samples a few seconds apart, applied to child processes the session left running)
- asks: which background processes did this session leave alive?
- runs: SessionEnd hook: reads `/proc`, takes children of the session pid, samples twice 2 s apart, writes the ones still alive with command and CPU delta to `scratch/dusk/leaks.txt`.
- costs: 0 at start unless a leak exists; one hook run, 2 s.
- rests on: `orphans.unref` (files); brain `idle-load-sweeper`.
- floor: never kills anything; lists only.
- dies if: two weeks with no leak found on real sessions.

### 265 `dusk.fingerprint`
- bred: `sleep.index` x `precommit-bundle`, grafting (index = hash table of memory; the gate half = check only what changed; child hashes settings and hook files)
- asks: did settings or hooks change while nobody watched?
- runs: SessionEnd stores SHA-256 of `.claude/settings.json`, every hook file and `CLAUDE.md` in `scratch/dusk/fp.json`. SessionStart prints names that differ.
- costs: 0 when unchanged.
- rests on: `sleep.index`; brain `precommit-bundle`.
- floor: one changed byte always reported (0 missed in 200 flips).
- dies if: git diff on the same files tells the session as cheaply.

### 266 `dusk.weight`
- bred: `budget.startgate` x `graveyard-open-item-idle-days`, heterosis (the gate measures start bytes once; the idle-days half measures change over days; the child shows the start load growing)
- asks: is the start load growing from session to session?
- runs: SessionEnd appends the byte sum of everything loaded at start to `scratch/dusk/weight.csv`. SessionStart prints one line only if growth exceeds 10% over 7 sessions.
- costs: 0 normally; 90 bytes on growth.
- rests on: `budget.startgate`; brain `graveyard-open-item-idle-days`.
- floor: the sum matches `budget.startgate` within 1%.
- dies if: growth never exceeds 10% in a month, so it never speaks.

### 267 `nap.gap`
- bred: `keep-going-latency` x `sleep.runner`, crossover (the skill measures idle gaps after a turn ends; the runner uses idle time; the child learns how long the idle time is)
- asks: how long do I usually have before the next prompt?
- runs: Stop hook stamps `scratch/nap/stop.ts`; UserPromptSubmit hook computes the gap and appends it to `gaps.csv`. `gap.py --median` prints the median and the 20th percentile.
- costs: 0 at start; two cheap hook runs a turn.
- rests on: brain `keep-going-latency`; `sleep.runner`.
- floor: hook time under 20 ms on 100 turns.
- dies if: the median gap is under 5 s, so no background work fits.

### 268 `nap.slice`
- bred: `sleep.runner` x `timebox.minutes`, symbiogenesis (the runner starts jobs; timebox fits a job to a budget; the child cuts each job to the 20th percentile idle gap)
- asks: how much background work fits before the user is back?
- runs: script `slice.py JOB...`: reads `gaps.csv` from `nap.gap`, runs queued jobs in order, stops starting new ones once elapsed passes the 20th percentile, defers the rest.
- costs: 0 at start.
- rests on: `sleep.runner`, `timebox.minutes`, `nap.gap`.
- floor: jobs started late block the next prompt for 0 s (checked on 50 gaps).
- dies if: a plain runner with a fixed 10 s cap blocks no more often.

### 269 `nap.hotlist`
- bred: `sleep.index` x `idle-load-sweeper`, pollination (sweeper groups what ate resources; the child groups which files were read most)
- asks: which files get read every session?
- runs: Stop hook counts Read calls per path from `transcript_path` into `scratch/nap/reads.json`. `hot.py --top 10` prints them. A preset may preload the top three.
- costs: 0 at start; one hook run a turn.
- rests on: `sleep.index`; brain `idle-load-sweeper`.
- floor: counts equal a grep of the transcripts on 10 sessions.
- dies if: the top ten change every session, so nothing is stable to preload.

### 270 `nap.links`
- bred: `sleep.cards` x `archive-restore-web`, grafting (the archive skill lists broken links between records; the child lists broken links between cards and notes)
- asks: which links in the notes I touched are now broken?
- runs: Stop hook: for each `.md` edited this turn (from the transcript), checks relative links and `[[wiki]]` names against disk; writes broken ones to `scratch/nap/links.txt`; prints nothing.
- costs: 0 at start; at most 120 bytes shown on request.
- rests on: `sleep.cards`; brain `archive-restore-web`.
- floor: no false positive on 100 working links.
- dies if: a link checker run by hand finds no more than the hook did.

