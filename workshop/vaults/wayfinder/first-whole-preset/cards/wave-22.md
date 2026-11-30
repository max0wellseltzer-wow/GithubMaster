# Wave 22: memory that outlives a session, part 2

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 211 `recall.pinned`
- bred: `memory.tiers` x `sleep.handoff`, grafting (tiers pick what matters; handoff survives a stop; pinning carries the top notes through compaction)
- asks: do the top notes survive a compaction?
- runs: PreCompact hook: prints the 5 top-tier note lines as the custom summary instruction; no other output.
- costs: about 600 bytes at each compaction.
- rests on: memory.tiers, sleep.handoff.
- floor: the first 3 turns after compaction answer 5 planted facts from the pinned notes at the same rate as before.
- dies if: after compaction fewer than 4 of 5 pinned facts come back.

### 212 `recall.firstturn`
- bred: `recall.situate` x `cache.handoff`, crossover (situate picks by place; handoff carries the last state; together they load only notes for today's branch)
- asks: which notes does this branch need first?
- runs: SessionStart hook: reads `git branch` and `git diff --name-only`, picks notes whose words match those paths, prints up to 800 bytes.
- costs: up to 800 bytes at start.
- rests on: recall.situate, cache.handoff.
- floor: no more bytes than the current start load on the wide task.
- dies if: the picked notes are cited less often than the current ones.

### 213 `recall.cited`
- bred: `recall.ledger` x `memory.boxes`, heterosis (ledger logs what was shown; boxes sort; counting citations shows what was used)
- asks: did the injected notes get used?
- runs: Stop hook: reads the final reply and the notes shown this session, writes cited or not per note to `scratch/cited.jsonl`; `cited.py` demotes notes unused 5 sessions in a row.
- costs: 0 at start; Stop runs once.
- rests on: recall.ledger, memory.boxes.
- floor: hook under 50 ms.
- dies if: demoted notes are cited again within 10 sessions more than 30% of the time.

### 214 `recall.expiry`
- bred: `memory.decay` x `memory.commitclock`, grafting (decay is smooth; commits are exact; a note tied to a commit or date expires exactly)
- asks: is this note past its end date?
- runs: SessionStart hook: reads `until: YYYY-MM-DD` or `until: <sha>` in notes, prints the expired ones; with `--drop` moves them to `archive/`.
- costs: about 100 bytes per expired note.
- rests on: memory.decay, memory.commitclock.
- floor: no note without an `until` line is touched.
- dies if: an expired note is shown as live in 1 of 10 trials.

### 215 `recall.diffnote`
- bred: `memory.changelog` x `recall.again`, crossover (again shows what was shown before; changelog shows what changed; the child shows only the change)
- asks: what changed in memory since I last looked?
- runs: SessionStart hook: reads last-seen time in `scratch/seen_at`, prints the changelog lines newer than it, then updates the time.
- costs: under 400 bytes at start.
- rests on: memory.changelog, recall.again.
- floor: prints nothing when nothing changed.
- dies if: its output is larger than a full index re-read on 3 of 10 sessions.

### 216 `recall.pathcheck`
- bred: `memory.graph` x `recall.edges`, heterosis (edges stores links; a path in a note that no longer exists is a dead link no one sees)
- asks: which notes name a file that is gone?
- runs: script `pathcheck.py`: pulls path-like words from notes, tests each with `os.path.exists` from the repo root, lists the dead ones.
- costs: 0 at start.
- rests on: memory.graph, recall.edges.
- floor: read only.
- dies if: more than 20% of its hits are real files (false alarms).

### 217 `recall.symbolcheck`
- bred: `recall.walk` x `memory.recipes`, crossover (walk follows links; recipes name functions; checking the name still exists catches rot)
- asks: does the function a note names still exist?
- runs: script `symbolcheck.py`: takes backticked identifiers in notes, greps `def`/`class` in the repo, lists the ones not found.
- costs: 0 at start.
- rests on: recall.walk, memory.recipes.
- floor: read only.
- dies if: fewer than 8 of 10 planted renamed symbols are found.

### 218 `recall.leitner`
- bred: `memory.tiers` x `spaced-repetition (far: Leitner boxes)`, mediant (tiers move by count; Leitner boxes move by success, a promote on use and a drop on a miss, which is less noisy)
- asks: should this note move up or down a tier?
- runs: script `leitner.py` and PostToolUse hook on Read of a memory file: a read that precedes a successful next call moves the note up one box; a failure moves it down.
- costs: 0 at start; hook under 30 ms.
- rests on: memory.tiers, a spaced-repetition scheme.
- floor: top-tier size stays at or under 20 notes.
- dies if: its top tier is cited no more often than the plain tiers' top tier.

### 219 `recall.palimpsest`
- bred: `memory.changelog` x `archaeology layering (far)`, pollination (a note that was rewritten keeps its older layers visible, so a lost fact can be found)
- asks: what did this note say before it was edited?
- runs: script `palimpsest.py <note>`: runs `git log -p` on the note, prints each layer with its date, marks lines that were deleted and never returned.
- costs: 0 at start.
- rests on: memory.changelog, git history.
- floor: read only.
- dies if: a planted deleted fact is not shown in 1 of 10 trials.

### 220 `recall.budgetcut`
- bred: `recall.pack` x `ic-decay`, heterosis (pack fills a budget by rule; rank correlation per byte picks notes that predict use)
- asks: which notes fit the byte cap with the most use per byte?
- runs: script `budgetcut.py --bytes N`: scores each note by past cited count over size, takes top by score until N bytes, prints the pack.
- costs: N bytes when loaded.
- rests on: recall.pack, ic-decay, recall.ledger.
- floor: at equal bytes the cited share is not below recall.pack's.
- dies if: at 2000 bytes its cited share is lower than recall.pack's on 20 sessions.

## Culled in waves 21-22
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| recall.antigen2 | immune-memory x memory.base, conjugation | duplicate of recall.antigen |
| recall.quizme | pilot-recall-before-reading x recall.exam, symbiogenesis | not buildable (needs a model to answer the quiz) |
| recall.summarise | memory.tiers x transcript-recall-test, grafting | not buildable (needs a model to summarise) |
| recall.ghostnote | atlas-empty-notes-witness x memory.base, mediant | depression: only reports an empty file |
| recall.emptycheck | atlas-empty-notes-witness x memory.clock, crossover | sterile: memory.clock with one extra test |
| recall.indrax | memory.indra x recall.sugram, reassortment | mimicry: borrows names only |
| recall.mood | memory.cloud x recall.focus, crossover | needs network (cloud sync) |
| recall.embed | recall.pack x recall.walk, symbiogenesis | not buildable (needs embeddings) |
| recall.reindexer | index-notes-selftest x memory.graph, mutation | sterile: memory.graph with a copy step |
| recall.nightly | memory.decay x memory.clock, meiosis | depression: thinner than both |
| recall.hotcold | recall.again x memory.tiers, crossover | duplicate of memory.tiers |
| recall.tagsuggest | recall.edges x recall.situate, pollination | not buildable (needs a model to tag) |
| recall.shardmem | memory.boxes x memory.cloud, grafting | needs network |
| recall.immunewall | immune-memory x recall.seen, heterosis | duplicate of recall.antigen |
| recall.recencyfix | recency-bias-in-memory x memory.decay, mutation | sterile: memory.decay with a different constant |
| recall.pilotpeek | pilot-recall-before-reading x recall.seen, crossover | not buildable (needs a person to guess) |
| recall.mapnotes | memory.graph x index.defs, grafting | duplicate of memory.graph |
| recall.dream | memory.recipes x sleep.handoff, symbiogenesis | not buildable (needs a model) |
| recall.tidepool | memory.tiers x tide (far: ocean tides), mediant | mimicry: borrows the tide name only |
| recall.sundial | memory.clock x sundial (far), crossover | mimicry: a clock with a new name |

Survival: 20 of 40 candidates (50%).
