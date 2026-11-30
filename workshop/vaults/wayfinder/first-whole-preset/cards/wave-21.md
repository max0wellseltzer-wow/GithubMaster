# Wave 21: memory that outlives a session, part 1

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 201 `recall.antigen`
- bred: `memory.errors` x `immune-memory`, crossover (remembers error signatures and flags a repeat at once; memory.errors only lists, immune-memory is not wired to tools)
- asks: has this exact failure happened before, and what fixed it?
- runs: PostToolUse, matcher Bash, on non-zero exit: hashes command head plus last stderr line, looks it up in `scratch/antigens.jsonl`, prints the stored fix if seen, else stores it. Reads and writes that file.
- costs: about 120 bytes per repeat hit; 0 at start.
- rests on: memory.errors, immune-memory.
- floor: no added latency over 50 ms per hook run on 100 failed commands.
- dies if: a replay of 30 past failures shows fewer than 10 repeat hits, or false hits on 3 or more.

### 202 `recall.aftershock`
- bred: `memory.changelog` x `memory-event-aftershock`, heterosis (changelog says what changed; aftershock says what broke after; together they name the bad edit)
- asks: did a memory edit make the next calls fail more?
- runs: script `aftershock.py <memory dir>`: reads memory.changelog entries and tool-error lines in the session log, counts errors in the 10 calls after each edit against the 10 before, prints edits with a rise.
- costs: 0 at start; script on demand.
- rests on: memory.changelog, memory-event-aftershock.
- floor: reports nothing on a session with no memory edits.
- dies if: over 20 past sessions it flags no edit that a human later judged bad.

### 203 `recall.blindspot`
- bred: `recall.absent` x `transcript-recall-test`, crossover (absent finds missing notes by guess; the transcript test uses real questions, so gaps are real)
- asks: which questions did I get asked that no note answers?
- runs: script `blindspot.py`: takes the first user line of each past transcript, drops stop words, checks whether any memory file holds 2 or more of its rare words, lists the unanswered ones.
- costs: 0 at start; script on demand.
- rests on: recall.absent, transcript-recall-test.
- floor: reads transcripts only; writes one list file.
- dies if: after adding a note for the top 5 gaps, the next 20 sessions do not ask them again at a lower rate than before.

### 204 `recall.recency`
- bred: `memory.tiers` x `recency-bias-in-memory`, heterosis (tiers rank by use; the bias test shows when new notes crowd out old true ones)
- asks: does the index show new notes over old ones that matter?
- runs: script `recency.py`: reads the index file with note dates, prints the share of the top 20 lines from the last 7 days and the same for notes cited 3 or more times.
- costs: 0 at start.
- rests on: memory.tiers, recency-bias-in-memory.
- floor: none; read only.
- dies if: the share of new notes in the top 20 matches the share in the whole index within 10 points.

### 205 `recall.halflife`
- bred: `memory.decay` x `ic-decay`, crossover (decay uses a guessed rate; rank correlation over horizons gives a measured one)
- asks: how many days until a note stops being used?
- runs: script `halflife.py`: for each note, age at last use from the recall ledger; Spearman of age against later use at 1, 7, 30 days; prints the age where it drops below 0.1.
- costs: 0 at start.
- rests on: memory.decay, ic-decay, recall.ledger.
- floor: none; read only.
- dies if: the fitted rate predicts next-month use no better than memory.decay's fixed rate.

### 206 `recall.testcopy`
- bred: `memory.boxes` x `index-notes-selftest`, grafting (boxes change the index; the selftest idea proves a change on a copy first)
- asks: does the new index still list every note?
- runs: script `testcopy.py <dir>`: copies the memory dir to a temp folder, rebuilds the index there, compares note count and links with the live index, exits 1 on a loss.
- costs: 0 at start.
- rests on: memory.boxes, index-notes-selftest.
- floor: never writes outside the temp copy.
- dies if: it passes an index that lost a note (planted on 5 trials).

### 207 `recall.stale`
- bred: `memory.clock` x `memory.graph`, crossover (clock knows dates and graph knows links; a stale note that others link to is the costly one)
- asks: which old notes are still linked from fresh ones?
- runs: script `stale.py`: lists notes older than 60 days with inbound links from notes under 14 days old, sorted by inbound count.
- costs: 0 at start.
- rests on: memory.clock, memory.graph.
- floor: read only.
- dies if: a manual check of the top 10 finds fewer than 5 that are wrong or outdated.

### 208 `recall.orphan`
- bred: `memory.base` x `recall.edges`, symbiogenesis (base holds notes, edges holds links; joined they find notes nothing points to)
- asks: which notes can never be reached?
- runs: script `orphan.py`: parses links in every note, prints notes with no inbound link and not in the index.
- costs: 0 at start.
- rests on: memory.base, recall.edges.
- floor: read only.
- dies if: orphans are found at under 90% of a planted set of 10.

### 209 `recall.dupe`
- bred: `memory.recipes` x `recall.seen`, heterosis (recipes repeat by hand; seen knows what was read; shingles catch near copies)
- asks: are two notes saying the same thing?
- runs: script `dupe.py`: 5-word shingles per note, Jaccard of 0.6 or more pairs, prints each pair with line counts.
- costs: 0 at start.
- rests on: memory.recipes, recall.seen.
- floor: read only.
- dies if: misses a planted duplicate pair in 3 of 10 trials, or flags more than 20% unrelated pairs.

### 210 `recall.contradict`
- bred: `memory.errors` x `memory.changelog`, crossover (notes that disagree on a number are found from the edit history, not by eye)
- asks: do two notes give different values for one thing?
- runs: script `contradict.py`: pulls `key: number` or `key = value` lines from all notes, prints keys with two values and the edit dates from the changelog.
- costs: 0 at start.
- rests on: memory.errors, memory.changelog.
- floor: read only.
- dies if: finds fewer than 8 of 10 planted conflicts.
