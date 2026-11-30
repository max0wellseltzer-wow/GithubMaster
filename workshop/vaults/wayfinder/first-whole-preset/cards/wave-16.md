# Wave 16: small start and cache checks by session event

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 151 `cache.gap`
- bred: `cache.keep` x `timebox.minutes`, heterosis (keep pings to hold the cache; the child only measures the idle gap and says plainly when the 5-minute window has lapsed, at no extra call)
- asks: has the cache already expired before this prompt?
- runs: UserPromptSubmit: stores the time of the last Stop in `scratch/cache/last.txt`; prints one line `gap 7m: cache cold` when the gap passes the window.
- costs: one line only on a lapse; one hook run per prompt.
- rests on: `cache.keep`, `cache.price`, `timebox.minutes`.
- floor: no line when the gap is under the window (0 false lines in 50 prompts).
- dies if: its lapse call disagrees with the usage record on 3 of 20 prompts.

### 152 `cache.resetlog`
- bred: `cache.price` x `compact.probe`, crossover (price estimates a break; the child records the real cost of each compaction, as prefix bytes before and after)
- asks: what did this compaction cost the cache?
- runs: PreCompact and SessionStart `compact`: write bytes of the start set before and after, to `scratch/cache/compact.tsv`.
- costs: 0 at start; two hook runs per compaction.
- rests on: `cache.price`, `compact.probe`.
- floor: none; logs only.
- dies if: the logged figure is more than 10 percent off the usage record on 5 compactions.

### 153 `cache.mcporder`
- bred: `cache.lint` x `json.skeleton`, crossover (lint hashes text; the child hashes the order of server and tool keys in `.mcp.json` and settings, since a reorder rewrites the prefix with no text change)
- asks: did the order of servers or tools change?
- runs: SessionStart: reads `.mcp.json` and `settings.json`, hashes the key order, compares with `scratch/cache/order.sha`, prints one line on a change.
- costs: 0 at start unless changed; one hook run per start.
- rests on: `cache.lint`, `json.skeleton`.
- floor: no line when the order is the same.
- dies if: a planted reorder goes unseen in 3 of 10 files, or the lint already reports it.

### 154 `cache.unused`
- bred: `index.cold` x `context-audit`, pollination (cold finds files not read; the child finds start sections never touched by any tool call in the last N transcripts, so they can leave the start)
- asks: which part of the start file did the session never use?
- runs: `unused.py --last N`: reads transcripts under the project folder, counts heading words found in tool calls and answers, prints sections with 0 hits.
- costs: 0 at start.
- rests on: `index.cold`; brain `context-audit`.
- floor: moving a 0-hit section out must keep the wide task right at the same rate.
- dies if: a section it calls unused is asked for in the next 10 sessions.

### 155 `cache.paths`
- bred: `cache.lint` x `secrets.write`, conjugation (lint finds change; the child finds text tied to one machine (home path, user name, host) that makes the prefix differ across machines)
- asks: does the start text hold anything only this machine has?
- runs: `paths.py FILE...`: greps for the home path, `whoami`, hostname, `/tmp/` names; prints line, kind.
- costs: 0 at start.
- rests on: `cache.lint`, `secrets.write`.
- floor: none; read only.
- dies if: no hit on the repo's start set after 3 machines are compared (nothing to find).

### 156 `cache.resume`
- bred: `cache.handoff` x `cache.freeze`, symbiogenesis (handoff carries state and freeze compares starts; the child checks that a resumed or cleared session loads the same prefix as the first start)
- asks: does a resume start with the same prefix as the original?
- runs: SessionStart `resume|clear`: hashes the start set, compares with `scratch/cache/first.sha`, prints one line on a difference.
- costs: 0 at start unless different.
- rests on: `cache.handoff`, `cache.freeze`.
- floor: no line when equal on 20 resumes.
- dies if: every resume differs for a cause no edit can change (nothing to fix).

### 157 `cache.siblings`
- bred: `trie-search` x `broadcast-spawn`, pollination (spawn writes many briefs; the child finds the shared opening of parallel briefs so the shared part goes first and is cached once)
- asks: do parallel subagent briefs share the same first bytes?
- runs: PreToolUse `Task`: appends the prompt's first 2 KB hash to `scratch/cache/briefs.tsv`; `siblings.py` prints the shared-prefix share of the last 10.
- costs: 0 at start; one hook run per spawn.
- rests on: brain `trie-search`, `broadcast-spawn`.
- floor: briefs pass through unchanged (0 bytes).
- dies if: the share is under 20 percent on a real 5-way spawn and a rewrite of the briefs does not raise it.

### 158 `cache.knee`
- bred: `cache.price` x `lagrange-points`, pollination (price gives one cost; the child finds the start size past which the cost per right answer climbs, from the logs)
- asks: how big can the start be before it costs more than it gives?
- runs: `knee.py`: reads `proof.tsv` and usage lines, fits cost against start bytes, prints the knee in bytes.
- costs: 0 at start.
- rests on: `cache.price`; brain `lagrange-points`.
- floor: none; read only.
- dies if: fewer than 30 logged sessions, or the knee moves by over 30 percent between two halves of the log.

### 159 `cache.hookbytes`
- bred: `cache.probe` x `budget.meter`, heterosis (probe sees the cache and meter sees tokens; the child gives bytes each hook injects per run, split into stable and changing)
- asks: which hook adds the most bytes, and does it add the same bytes each time?
- runs: every event, no matcher: `hookbytes.py` wraps nothing; it reads transcript injected-context records and prints bytes per hook and the share that varied.
- costs: 0 at start; the read happens by hand.
- rests on: `cache.probe`, `budget.meter`.
- floor: none; read only.
- dies if: its totals differ from the transcript by over 5 percent on 3 sessions.

### 160 `cache.stub`
- bred: `cache.startfile` x `reads.outline`, graft (startfile guards size by warning; the child writes the fix: it moves a long section to a file and leaves a one-line pointer, dry run first)
- asks: how small can the start file be made without losing the section?
- runs: `stub.py FILE --over N [--apply]`: prints the sections over N bytes and the pointer lines that replace them; writes only with `--apply`, leaving the old text in `docs/`.
- costs: saves bytes at start; the pointer line costs about 80 bytes a section.
- rests on: `cache.startfile`, `reads.outline`.
- floor: the wide task stays as right as with the full file.
- dies if: the pointers are not followed when needed on 5 of 10 questions about a moved section.

## Culled in waves 15-16
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `cache.mirror` | cache.freeze x content-store, graft | sterile: freeze with a copy of the files |
| `cache.trie` | cache.lint x trie-search, crossover | duplicate of cache.order |
| `cache.sort` | cache.tail x context-audit, mutation | sterile: cache.tail lightly edited |
| `cache.embed` | context-prefix-chunks x cache.startfile, graft | not buildable: needs a model for the locator line |
| `cache.locator` | context-prefix-chunks x content-store, cofix | depression: adds bytes to the start to save none |
| `cache.ttl` | cache.keep x cache.price, crossover | duplicate of cache.gap |
| `cache.sweep` | cache.keep x sweep.project, graft | mimicry: borrows sweep's name, pings like cache.keep |
| `cache.attractor` | lagrange-points x cache.price, pollination | depression: the cost model is thinner than cache.knee |
| `cache.memlock` | cache.startfile x memory.base, conjugation | duplicate of cache.startfile |
| `cache.sleepwarm` | cache.keep x sleep.runner, crossover | not buildable: needs a call at idle |
| `cache.ngram` | sequence-prefix-trap x cache.lint, mutation | depression: thinner than cache.depth |
| `cache.canon` | cache.tail x json.skeleton, crossover | sterile: sorts JSON keys, which cache.mcporder already checks |
| `cache.bill` | cache.price x budget.bill, heterosis | duplicate of budget.bill |
| `cache.gate` | cache.startfile x budget.startgate, crossover | duplicate of budget.startgate |
| `cache.rewrite` | cache.headless x caveman.core, graft | not buildable: needs a model to rewrite |
| `cache.shared` | content-store x subagents.lean, symbiogenesis | depression: thinner than cache.siblings |
| `cache.dns` | trie-search x prove-the-read, mutation | mimicry: borrows the trie name, no cache link |
| `cache.rotate` | lagrange-points x cache.handoff, reassortment | not buildable: no stable output to rotate |

Survival: 20 of 38 candidates (53%).
