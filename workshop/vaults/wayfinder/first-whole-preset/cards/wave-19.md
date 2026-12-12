# Wave 19: index and search structures built by code, part one

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 181 `index.stale`
- bred: `index.changed` x `index-staleness-sweep`, crossover (it names the missing and the extra notes, where changed only says a file differs)
- asks: which notes does the index miss, and which index lines point at nothing?
- runs: `stale.py <index.md> <folder>`; SessionStart, no matcher, prints at most 10 lines. Reads the index and a directory listing; writes nothing.
- costs: 0 at start; 10 lines at most when stale; one run per session.
- rests on: index.changed, index.sections; brain skill index-staleness-sweep.
- floor: a clean index prints 0 bytes; start time up by no more than 50 ms on 2,000 notes.
- dies if: it misses a note added by hand in 20 trials, or the brain skill's sweep run by hand is as quick to use.

### 182 `index.ring`
- bred: `index.chunks` x `consistent-hash`, grafting (chunks go to shards by a hash ring, so adding a shard moves about 1/n of them, not all (plain modulo moves nearly all))
- asks: which shard file holds this key, and how many keys move if I add a shard?
- runs: `ring.py put|get|add-shard`; a library other index cards import. Reads and writes `scratch/ring/`.
- costs: disk only.
- rests on: index.chunks (card 023); brain skill consistent-hash.
- floor: put then get returns the same bytes on 1,000 inputs.
- dies if: adding a fifth shard moves more than 35% of 10,000 keys.

### 183 `index.bm25`
- bred: `index.words` x `information-retrieval-scientist`, heterosis (ranked hits by BM25 where words gives an unranked list)
- asks: which section answers this question best?
- runs: `bm25.py "<words>" -n 5` over `index.words` postings; prints path:line and score, nothing else.
- costs: 0 at start; one run per query.
- rests on: index.words, index.sections; brain skill information-retrieval-scientist.
- floor: the same recall as index.words on 30 queries.
- dies if: the right section is not in the top 3 for at least 24 of 30 queries (words alone gets it in the top 3 as often).

### 184 `index.shard`
- bred: `index.trigram` x `consistent-hash`, crossover (a trigram index split by directory rebuilds one shard, not all)
- asks: can I rebuild only the part of the trigram index that changed?
- runs: `shard.py build|query`; PostToolUse on Write|Edit marks the touched shard dirty; the next query rebuilds only dirty shards. Writes `scratch/tri/<n>.bin`.
- costs: 0 at start; hook under 20 ms.
- rests on: index.trigram (card 021); brain skill consistent-hash.
- floor: same hits as the whole index on 50 queries, none missing.
- dies if: a one-file edit rebuilds more than 1/4 of the bytes of a full build.

### 185 `index.prefix`
- bred: `index.sugram` x `skills-index`, graft (a sorted-prefix table gives name completion in one lookup where sugram scans)
- asks: which known names start with these letters?
- runs: `prefix.py <letters>`; reads a sorted names file by binary search; prints up to 8 names.
- costs: 0 at start; one run per call.
- rests on: index.sugram; brain skill skills-index.
- floor: every name sugram returns is returned.
- dies if: binary search is not at least 3 times quicker than sugram on a 50,000-name list.

### 186 `index.fuzzy`
- bred: `index.sugram` x `information-retrieval-scientist`, crossover (edit-distance 1 matches catch typos that sugram's exact grams miss)
- asks: what did they mean by this misspelt name?
- runs: `fuzzy.py <word>`; reads the names file; prints the 3 nearest by edit distance of 2 or less.
- costs: 0 at start.
- rests on: index.sugram, index.words; brain skill information-retrieval-scientist.
- floor: no wrong first answer where sugram was right, on 40 clean queries.
- dies if: on 40 typo queries it does not fix at least 30 (sugram fixes fewer).

### 187 `index.fence`
- bred: `index.hash` x `forward-spec-hash-verify`, symbiogenesis (index.hash plus a frozen-spec check, so a changed index cannot be used silently)
- asks: is the index still the one that was sealed?
- runs: PreToolUse, matcher `Bash`; before a command that runs a query script, compares the sealed hash in `index.seal.json` to the file. Blocks with one line on mismatch.
- costs: 0 at start; hook under 15 ms.
- rests on: index.hash; brain skill forward-spec-hash-verify.
- floor: no false block on 100 unchanged runs.
- dies if: it fails to block a one-byte change in 20 of 20 trials is the bar; one miss kills it.

### 188 `index.delta`
- bred: `index.changed` x `index.chunks`, symbiogenesis (re-digest only changed chunks of a changed file, where changed re-reads the whole file)
- asks: which part of this file changed since the last digest?
- runs: `delta.py <file>`; compares chunk hashes stored under `scratch/chunks/`; prints changed line ranges.
- costs: disk only.
- rests on: index.changed, index.chunks (cards 023, 024).
- floor: a changed file always shows at least its changed range.
- dies if: on a 1-line edit of a 2,000-line file it prints more than 100 lines of range.

### 189 `index.rank`
- bred: `index.defs` x `reads.search`, heterosis (defs ranked by what the session just read, not only by global counts)
- asks: which definitions matter for the file I am in?
- runs: `rank.py --budget N`; reads the session's read log and `index.defs` output; prints definitions cut to N tokens.
- costs: 0 at start; N when a preset loads it.
- rests on: index.defs (card 022), reads.search.
- floor: every public definition of a named file stays findable.
- dies if: the top 10 hold the needed definition less often than plain index.defs does, on 20 edits.

### 190 `index.stem`
- bred: `index.words` x `information-retrieval-scientist`, grafting (word stems fold plurals and endings, so `indexes` finds `index`)
- asks: does the query miss because of an ending?
- runs: `stem.py` adds a stemmed key to the `index.words` build; a suffix-stripping rule list under 30 rules.
- costs: disk only; postings grow under 10%.
- rests on: index.words; brain skill information-retrieval-scientist.
- floor: no exact match is lost on 50 queries.
- dies if: recall rises by under 5 points on 40 queries with endings.
