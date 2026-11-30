# Wave 38: far crosses, part two: tumors, ethograms, foraging, trace DNA, self and non-self, insurance, evidence, openings, caustics, blooms

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 371 `contact.inhibit`
- bred: `wip.cap` x `cancer-biologist`, crossover (cells stop dividing at contact; new files stop when a folder is crowded, which a global cap does not see)
- asks: Is one folder growing unchecked?
- runs: PreToolUse, matcher `Write`: on a new file, counts files in the folder made this session; at 6 prints one line naming the folder and asks to reuse a file.
- costs: 0 at start; one run per Write.
- rests on: `wip.cap`, `cancer-biologist`.
- floor: No block on a normal 3-file feature; wide task right answers equal.
- dies if: Sessions with the piece make no fewer new files in a planted sprawl task.

### 372 `ethogram.tally`
- bred: `budget.count` x `behavioral-ecologist`, pollination (a versioned ethogram: every tool call is binned look, change, test, wait, and the time budget shows where a session lives)
- asks: Where did this session spend its calls?
- runs: Script `ethogram.py transcript.jsonl`: bins calls by tool name and command word, prints a 4-row table of counts and bytes.
- costs: Disk only; on demand or at Stop.
- rests on: `budget.count`, `behavioral-ecologist`.
- floor: Bin counts sum to the call count on 10 transcripts.
- dies if: A hand label of 50 calls disagrees with its bins in over 5.

### 373 `forage.leave`
- bred: `reads.search` x marginal value theorem, heterosis (leave the patch when the yield per call drops under the session average; neither parent says when to stop searching)
- asks: Should the next search be the last?
- runs: PostToolUse, matcher `Grep|Glob|Read`: counts new files seen per call; when the last 3 calls average under half the session mean, prints "yield low: answer from what you have".
- costs: 0 at start; one run per search call.
- rests on: `reads.search`, `behavioral-ecologist`, marginal value theorem.
- floor: Right answers on the wide task not lower by more than 1 in 10.
- dies if: Search calls per task do not fall by at least 15 percent.

### 374 `edna.trace`
- bred: `bisect.gallop` x `molecular-ecologist`, pollination (environmental DNA: a deleted thing leaves traces; after rm, the name is searched in the repo)
- asks: What still points at the file I just deleted?
- runs: PostToolUse, matcher `Bash`: on `rm` or `git rm`, runs a plain text search for the base name in tracked files and prints up to 5 hits.
- costs: 0 at start; one run per delete.
- rests on: `bisect.gallop`, `molecular-ecologist`.
- floor: Finds every planted reference in 10 deletes; runs under 1 second on the repo.
- dies if: A test with 5 planted dangling references shows fewer than 4 found.

### 375 `self.nonself`
- bred: `watch.todos` x `immunologist`, reassortment (central tolerance: warnings seen in the baseline run are self and hidden; only a new line shows)
- asks: What is new in this output compared with before my change?
- runs: PostToolUse, matcher `Bash`: for build and test commands, hashes lines to `scratch/self.set` on the first run, then shows only lines not in the set.
- costs: 0 at start; one run per matching Bash.
- rests on: `watch.todos`, `immunologist`, `ledger-tolerance-audit`.
- floor: All new errors show in 20 planted changes; none hidden.
- dies if: A planted new warning equal to an old one in text is lost, so the piece fails the check.

### 376 `churn.premium`
- bred: `budget.forecast` x insurance pricing, mediant (premium by risk: only the top tenth of files by commit churn get a warning line before an edit)
- asks: Is this the file where past edits went wrong?
- runs: PreToolUse, matcher `Edit`: reads `git log --name-only -200` counts once per session; for top-decile files prints churn count and last reverting commit.
- costs: 0 at start; one git call per session.
- rests on: `budget.forecast`, `watch.reverts`, insurance premium by risk.
- floor: No line on the other 90 percent of files.
- dies if: Edits to flagged files fail no more often than unflagged in 50 past commits.

### 377 `stale.claim`
- bred: `budget.startgate` x limitation periods in law, crossover (a note citing a file expires when that file changed after the note; a gate by size cannot know)
- asks: Which notes now say something false?
- runs: SessionStart: reads notes with a `cites:` line, compares each cited file mtime to the note; prints names of stale notes in one line.
- costs: Under 150 bytes at start; one run per session.
- rests on: `budget.startgate`, `memory.clock`, `compose-law-files`.
- floor: Zero stale-looking flags on notes whose cited files are untouched.
- dies if: A planted stale note is not named, or a fresh note is flagged twice in 10.

### 378 `chess.openbook`
- bred: `breath.commit` x chess opening books, grafting (the first moves of past passing sessions become a book for the same repo)
- asks: What did a session that worked do first here?
- runs: Stop: if the session passed, saves its first 3 tool names and targets to `scratch/book.tsv`; SessionStart prints the most common opening for this repo.
- costs: Under 200 bytes at start; one run per Stop.
- rests on: `breath.commit`, `sleep.fold`.
- floor: Time to first edit on the wide task not worse.
- dies if: Sessions with the book are not at least 10 percent shorter to the first right edit.

### 379 `caustic.files`
- bred: `recent.files` x `caustics`, crossover (where many edit paths focus: files touched on most days by most commits mark where the design is bent)
- asks: Which files do all changes pass through?
- runs: Script `caustic.py --days 30`: reads `git log`, scores each file by distinct days times distinct co-edited files, prints the top 10.
- costs: Disk only; on demand.
- rests on: `recent.files`, `caustics`.
- floor: Top 10 contains the known hub files of the repo.
- dies if: A plain commit count ranks the same top 10.

### 380 `bloom.spike`
- bred: `budget.meter` x `biological-oceanographer`, heterosis (a bloom is a sudden burst over a baseline; one tool output far over the running median is named before it sinks the session)
- asks: Which single output just ate the session?
- runs: PostToolUse, no matcher: keeps the running median of output bytes; when one output is over 20 times the median and over 20 KB, prints its size and the share of the context so far.
- costs: 0 at start; one run per call.
- rests on: `budget.meter`, `biological-oceanographer`.
- floor: No alert in 10 normal sessions.
- dies if: It fires on fewer than 3 of 5 planted giant outputs.

## Culled in waves 37-38
| candidate | parents x operator | why culled |
|---|---|---|
| tit.tat | `route.bargain` x game theory, crossover | not buildable: ignoring of a hook cannot be read from a transcript |
| tumor.angiogenesis | `budget.cap` x `cancer-biologist`, mediant | duplicate of `budget.cap` with a new name (mimicry) |
| stem.potency | `sleep.fold` x `stem-cell-biologist`, grafting | sterile: sleep.fold lightly edited |
| ocean.thermocline | `budget.meter` x `biological-oceanographer`, mediant | depression: thinner than bloom.spike |
| immune.vaccine | `watch.reverts` x `immunologist`, crossover | duplicate of immune.clonal |
| options.theta | `memory.clock` x options decay, mediant | duplicate of decay.halflife |
| market.circuit | `breaker.trip` x exchange circuit breakers | duplicate of `breaker.trip` (mimicry) |
| law.precedent | `recent.files` x case law, grafting | duplicate of phage.induce |
| zipf.vocab | `words.coined` x Zipf, crossover | sterile: words.coined with a counter |
| quantum.collapse | `reads.once` x quantum-information-scientist | not buildable: no real measure |
| thermo.anneal | `bisect.gallop` x `thermodynamics-engineer` | depression: random retries lose to gallop |
| evo.drift | `sleep.fold` x `evolutionary-biologist` | not buildable: no population in one session |
| poker.pot | `budget.price` x poker pot odds | sterile: budget.price lightly edited |
| food.web | `route.pool` x ecology food webs | not buildable: needs a model to weigh links |
| tide.pool | `reads.once` x `biological-oceanographer` | duplicate of `reads.once` |
| go.liberties | `wip.cap` x Go | mimicry: borrows the name only |
Survival: 20 of 36 candidates (56%).
