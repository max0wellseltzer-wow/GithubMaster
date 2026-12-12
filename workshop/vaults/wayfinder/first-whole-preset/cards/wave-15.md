# Wave 15: what keeps the cached prefix the same, found by code

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 141 `cache.blame`
- bred: `cache.lint` x `content-store`, graft (lint says a source changed; the child keeps the old bytes by hash and shows the changed lines)
- asks: which line of which start file broke the prefix?
- runs: SessionStart (no matcher): `blame.py` hashes each start-loaded source, stores new blobs by sha256 under `scratch/cache/blobs/`, writes a line diff against the last start to `scratch/cache/blame.txt`.
- costs: 0 at start (it prints nothing); one hook run per start; disk only.
- rests on: `cache.lint`, `index.chunks`; brain `content-store`.
- floor: start bytes unchanged; hook under 200 ms on a 20-file start.
- dies if: the diff names the wrong file on 10 planted one-line edits, or a person finds the culprit as fast with `git diff`.

### 142 `cache.depth`
- bred: `cache.freeze` x `sequence-prefix-trap`, heterosis (freeze says same or not; the child gives the byte offset of the first difference and the share of prefix kept, and guesses it before looking)
- asks: how much of the cached prefix survives this edit?
- runs: `depth.py A B`: reads two saved start dumps, prints first differing byte offset and kept share. Called by `cache.blame`; also a SessionStart hook with no output.
- costs: 0 at start; one run per start.
- rests on: `cache.freeze`, `cache.probe`; brain `sequence-prefix-trap` (predict before you look).
- floor: the dump files must be byte-identical to what the session loads (0 bytes off).
- dies if: the offset disagrees with the real `cache_read` tokens on 5 of 10 paired starts by more than 10 percent.

### 143 `cache.order`
- bred: `cache.tail` x `trie-search`, crossover (tail moves volatile text last; the child ranks every source by how often it changed, so the order can be set from data not guesses)
- asks: in what order should start sources load so the stable ones come first?
- runs: `order.py --last 30`: reads `scratch/cache/blame.txt` history, builds a trie of source paths, prints sources sorted by change count, stable first. Advice only; edits nothing.
- costs: 0 at start.
- rests on: `cache.tail`, `cache.blame`; brain `trie-search`.
- floor: no change to any file; advice only.
- dies if: the proposed order does not raise the cache-read share on a replayed 20-start log.

### 144 `cache.churn`
- bred: `cache.lint` x `watch.churn`, crossover (lint sees one pair of starts; the child counts changes over the last N starts so a one-off is told from a habit)
- asks: which start source changes most often?
- runs: `churn.py --last N`: reads the blame history, prints changes per source, top 5.
- costs: 0 at start.
- rests on: `cache.lint`, `watch.churn`.
- floor: none; read only.
- dies if: its top source is not the one a person names after reading the log by hand, on 3 logs.

### 145 `cache.pins`
- bred: `cache.startfile` x `context-version-premortem`, symbiogenesis (startfile guards edits; the child finds claims in start files that go stale by themselves (versions, dates, counts) before they break the prefix)
- asks: which lines in the start files will change without anyone editing them?
- runs: `pins.py FILE...`: regex for version numbers, dates, counts and `latest`; prints line, kind. Run by hand or at SessionStart with no output.
- costs: 0 at start.
- rests on: `cache.startfile`; brain `context-version-premortem`.
- floor: false alarms at most 2 per 100 lines on the repo's CLAUDE.md files.
- dies if: it misses a planted pinned claim on 3 of 10, or flags more than 10 lines that never change.

### 146 `cache.proof`
- bred: `cache.probe` x `prove-the-read`, crossover (probe measures the cache from the usage record; the child also logs a sha of each start chunk, so a miss can be tied to a chunk)
- asks: which start chunk was different when the cache missed?
- runs: SessionStart: `proof.py` writes `chunk, sha, bytes` per start source to `scratch/cache/proof.tsv`. Stop: appends the usage line's cache-read figure.
- costs: 0 at start; two hook runs per session.
- rests on: `cache.probe`; brain `prove-the-read`.
- floor: start bytes unchanged.
- dies if: on 10 sessions with a planted miss the table does not point at the planted chunk.

### 147 `cache.clock`
- bred: `cache.lint` x `context-audit`, conjugation (audit finds waste; the child finds time and random text a hook prints into the start (dates, pids, temp names))
- asks: which start hook prints something that differs every run?
- runs: `clock.py`: runs each SessionStart hook in `settings.json` once with stdin `{}`, greps stdout for dates, times, pids, uuids; prints hook and match.
- costs: 0 at start.
- rests on: `cache.lint`; brain `context-audit`.
- floor: it never runs a hook with a side effect (it skips any hook not on its allow list).
- dies if: it misses a planted date in 3 of 10 hooks, or it runs a hook that writes.

### 148 `cache.rerun`
- bred: `cache.freeze` x `twice.diff`, heterosis (freeze compares two sessions; the child runs each start hook twice in a row and compares, so it finds unstable output in one minute)
- asks: is each start hook's output the same twice running?
- runs: `rerun.py`: for each SessionStart hook on its allow list, runs twice, hashes stdout, prints hooks that differ.
- costs: 0 at start.
- rests on: `cache.freeze`, `twice.diff`.
- floor: none; read only.
- dies if: it calls a hook stable that the next session shows to differ, on 5 hooks.

### 149 `cache.fence`
- bred: `cache.startfile` x `cache.tail`, graft (startfile warns on edits and tail moves text; the child adds one marker line in a start file, and any edit above it is warned, below it is allowed)
- asks: where does the stable part of this file end?
- runs: PreToolUse `Edit|Write`: if the file has the line `<!-- volatile below -->`, an edit above it prints one warning line; below it, nothing.
- costs: one line in each fenced file; one hook run per edit.
- rests on: `cache.startfile`, `cache.tail`.
- floor: edits below the marker pass with 0 warnings.
- dies if: people edit above the marker as often as before (warnings do not change it) over 20 edits.

### 150 `cache.twins`
- bred: `content-store` x `context-audit`, graft (audit counts bytes; the child finds a paragraph that appears in two start files by hash, so one copy can go)
- asks: is the same paragraph loaded twice at start?
- runs: `twins.py FILE...`: splits on blank lines, hashes each paragraph, prints repeats with both files. Read only.
- costs: 0 at start; a saved copy is the cost saved.
- rests on: brain `content-store`, `context-audit`.
- floor: deleting a twin must not lower right answers on the wide task.
- dies if: fewer than 3 repeats on the repo's real start set (nothing to save).
