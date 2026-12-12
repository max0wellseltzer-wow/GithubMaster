# Wave 20: index and search structures built by code, part two

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 191 `index.inverted`
- bred: `index.words` x `index.sections`, crossover (words found by section, so the answer is a heading and not a line)
- asks: which heading holds this word?
- runs: `inverted.py <word>`; reads the section table; prints heading path.
- costs: 0 at start.
- rests on: index.words, index.sections.
- floor: every word hit maps to one heading.
- dies if: the heading is wrong in more than 2 of 30 spot checks.

### 192 `index.minhash`
- bred: `index.bloom` x `trim.novel`, heterosis (an estimate of near-duplicate overlap, where bloom answers only seen or not)
- asks: is this text nearly a copy of something stored?
- runs: `minhash.py <file>`; 64 hashes per file under `scratch/mh/`; prints best overlap and the file.
- costs: disk only.
- rests on: index.bloom, trim.novel.
- floor: no exact copy is called new.
- dies if: it calls a 90% copy under 70% on 20 pairs.

### 193 `index.cascade`
- bred: `index.bloom` x `index.trigram`, grafting (bloom first, then trigram, so most misses cost one lookup)
- asks: does this string occur at all, cheaply?
- runs: `cascade.py <string>`; checks bloom, then trigram only on a maybe.
- costs: 0 at start.
- rests on: index.bloom, index.trigram (card 021).
- floor: no hit lost against trigram alone on 50 queries.
- dies if: misses are not at least 2 times quicker than trigram alone.

### 194 `index.tombstone`
- bred: `index.cold` x `index-staleness-sweep`, pollination (deleted notes leave a marker, so the index drops them without a rebuild)
- asks: which index lines are for deleted files?
- runs: `tombstone.py <index.md>`; lists dead lines; with `--apply` rewrites the index.
- costs: 0 at start.
- rests on: index.cold; brain skill index-staleness-sweep.
- floor: live lines are byte-identical after apply.
- dies if: it removes a live line in any of 20 trials.

### 195 `index.seal`
- bred: `index.hash` x `forward-spec-hash-verify`, crossover (one sealed file of hashes for every index, checked in one pass)
- asks: were any of my indexes changed behind my back?
- runs: `seal.py write|check`; writes `index.seal.json`; SessionStart prints one line on mismatch.
- costs: 0 at start; 1 line on mismatch.
- rests on: index.hash; brain skill forward-spec-hash-verify.
- floor: no false alarm over 50 sessions.
- dies if: start time rises over 30 ms with 20 indexes.

### 196 `index.lookup`
- bred: `trim.search` x `index.finder`, mediant (a path-and-line answer first, with context only on request, between trim.search and finder)
- asks: where is it, in one line?
- runs: PostToolUse, matcher `Grep`; trims results over 40 lines to path:line plus the first 20.
- costs: 0 at start; hook under 15 ms.
- rests on: trim.search, index.finder.
- floor: the wanted line is still in the output on 30 greps.
- dies if: output bytes fall under 30% against trim.search alone.

### 197 `index.alias`
- bred: `index.finder` x `skills-index`, grafting (a one-line reach-for-this note per name, found by word)
- asks: which piece do I want for this job?
- runs: `alias.py <words>`; reads a generated catalog; prints 5 names with one line each.
- costs: 0 at start.
- rests on: index.finder; brain skill skills-index.
- floor: the right name is in the top 5 as often as with finder.
- dies if: fewer than 24 of 30 jobs find the right piece.

### 198 `index.vocab`
- bred: `index.words` x `sleep.index`, crossover (a vocabulary file of words used in the notes, rebuilt at stop, for query rewriting)
- asks: which words does this repo actually use?
- runs: Stop hook; writes `scratch/vocab.txt` sorted by count; no reads at start.
- costs: 0 at start; hook under 100 ms.
- rests on: index.words, sleep.index.
- floor: stop time rises under 100 ms on 2,000 notes.
- dies if: no query on 30 is improved by a rewrite from it.

### 199 `index.size`
- bred: `index.count` x `index.cold`, mediant (per-folder bytes and counts so cold folders show first)
- asks: which folders are big and never read?
- runs: `size.py <root>`; prints 10 folders by bytes over days since last read.
- costs: 0 at start.
- rests on: index.count, index.cold.
- floor: totals match `du` within 1%.
- dies if: the top 10 holds no folder that du's top 10 lacks.

### 200 `index.merge`
- bred: `index.chunk` x `index.chunks`, meiosis (one merge pass joins small shard files, so file count stays low)
- asks: can I join the many small index files?
- runs: `merge.py <dir>`; joins files under 4 KB; prints before and after counts.
- costs: disk only.
- rests on: index.chunk, index.chunks.
- floor: every key still returns its bytes.
- dies if: file count falls under 50% on a 500-file store.

## Culled in waves 19-20
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `index.rrf` | index.words x index.trigram, mediant | duplicate of index.bm25 idea; no gain |
| `index.ringsearch` | consistent-hash x reads.search, crossover | depression: thinner than both |
| `il-scientist` | index-staleness-sweep x information-retrieval-scientist, conjugation | mimicry: borrows a name only |
| `index.skiplist` | index.bits x index.count, crossover | duplicate of index.sorted |
| `index.nbest` | skills-index x index.finder, reassortment | sterile: finder lightly edited |
| `index.llmrank` | index.words x information-retrieval-scientist | not buildable: needs a model call |
| `index.embed` | index.words x skills-index | not buildable: needs a model |
| `index.remote` | index.hash x consistent-hash | not buildable: needs network |
| `index.btree` | index.sections x index.defs | not buildable under 150 lines |
| `index.cursorfix` | [found] Cursor indexing x index.cold | not buildable: names an outside program |
| `index.notion` | [found] Notion search x index.finder | not buildable: network |
| `index.pages` | index.chunk x index.chunks | duplicate of index.merge |
| `index.hashagain` | index.hash x forward-spec-hash-verify | duplicate of index.fence |
| `index.checkall` | index-notes-selftest x index.sections | sterile: selftest lightly edited |
| `index.autosleep` | sleep.index x index.cold | depression: thinner than sleep.index |
| `index.rewrite` | index.stem x index.fuzzy | depression: each part is thinner than its parent |
| `index.topk` | index.count x trim.search | sterile: trim.search lightly edited |
| `index.spec` | forward-spec-hash-verify x index-notes-selftest | mimicry: borrows a name only |

Survival: 20 of 38 candidates (52.6%).
