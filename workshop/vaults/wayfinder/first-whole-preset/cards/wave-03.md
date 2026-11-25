# Wave 3: search structures built by code, and recall from them

Index and legend: `../19-the-hundred-cards.md`. No piece here calls a model.

### 021 `index.trigram`
- asks: where does this exact string occur?
- runs: a Rust program builds a positional trigram index and answers from the two rarest trigrams; a Python fallback gives the same answers. The piece refuses without one of them.
- costs: 0 at start. The index on disk is about 3 times the text (S20's figure).
- rests on: S20, S22; Max's answer 4 (compiled code with a fallback and a measured gain).
- floor: the same hits as grep on 50 queries, none missing.
- dies if: the compiled program is not at least 5 times the fallback on the brain repo, or grep is as fast at that size.

### 022 `index.defs`
- asks: what is defined where, within a token budget?
- runs: `defs.py --budget N`: definitions by parser (`ast` for Python, a line pattern elsewhere), ranked by how often each is referred to, cut to the budget.
- costs: 0 at start unless a preset loads it; then N.
- rests on: S21. Nearest neighbour: graphify's map. The delta is the budget and the ranking.
- floor: every public definition of a named file is findable through it.
- dies if: graphify's map does the same within the same budget.

### 023 `index.chunks`
- asks: has this content been stored already?
- runs: `chunks.py`: content-defined cuts, each chunk stored once by SHA-256 under `scratch/chunks/`; put, get, has. A library cards 032, 033 and 039 import.
- costs: disk only.
- rests on: restic's design document; system 2.
- floor: put then get returns the same bytes on 1,000 random inputs; one changed line re-stores one or two chunks.
- dies if: whole-file hashing gives the same saving on the wide task.

### 024 `index.changed`
- asks: is this file unchanged since it was last digested?
- runs: `changed.py`: a table of content hashes kept across sessions; one call answers for a file or a tree.
- costs: 0 at start.
- rests on: far parent `bloon` (left over: a cross-session "unchanged since digested").
- floor: never says "unchanged" for a changed file (0 in 1,000).
- dies if: git's own status answers it as cheaply everywhere it is used.

### 025 `index.sections`
- asks: which section of memory does this prompt need?
- runs: an index of memory sections built by code (headings, ids, rare words); a UserPromptSubmit hook pages in the best one, through card 015.
- costs: one hook run a prompt. At most one section, capped.
- rests on: bred child `indram` (left over: no triggers written by hand).
- floor: the right section is paged for 16 of 20 frozen prompts; nothing is paged for an off-topic prompt.
- dies if: under 16 of 20.

### 026 `recall.situate`
- asks: does a chunk say where it came from?
- runs: `situate.py`: one line in front of every stored chunk, built by code: path, heading chain, the enclosing definition.
- costs: one line a chunk in the store. Nothing in the context until a chunk is packed.
- rests on: S13 (there the line is written by a model; here by code: that delta is the experiment).
- floor: search over situated chunks finds no fewer right chunks on the frozen questions.
- dies if: retrieval failures are not lower than without the line.

### 027 `recall.pack`
- asks: what are the best 1,500 tokens for this question?
- runs: `pack.py <question>`: takes ranked chunks from any index, drops repeats, fills the budget, prints the bundle.
- costs: 0 at start. At most 1,500 tokens when used.
- rests on: F12 (34 of 36 at 2,500 tokens against 33 of 36 at 88,600, in Max's cowork test); system 6.
- floor: the answer is inside the bundle for 30 of 36 frozen questions over the cowork compilation.
- dies if: under 30 of 36.

### 028 `recall.edges`
- asks: does order inside the bundle change the answer?
- runs: an option of `pack.py`: best passages first and last, and the single best one at both ends.
- costs: one passage repeated.
- rests on: S6; bred child `edgecus` (left over: the repeat at both ends).
- floor: no worse than plain best-first on the frozen questions.
- dies if: a tie with best-first: then it is cut and the tie recorded.

### 029 `recall.focus`
- asks: can a small context be built before the model reads anything?
- runs: longrun's `focus.py`, installed as a piece and called through card 015.
- costs: one hook run a prompt.
- rests on: language assignment 3; F12 is its receipt in cowork; no bench row here yet.
- floor: on `recall-exam.toml`, no fewer right answers than a session searching by itself.
- dies if: it loses to `pack.py` over the trigram index on the same questions.

### 030 `index.finder`
- asks: can one finder stand in for every list a session carries at start?
- runs: `find.py <words>` over tools, skills (the librarian), pieces and memory sections, one ranking. A preset built on it lists the finder and almost nothing else.
- costs: one line at start. One process a lookup.
- rests on: S9 (150,000 tokens to 2,000, the source's number); system 9.
- floor: the right tool or skill is found on 18 of 20 tasks.
- dies if: found on fewer than 18, or sessions stop looking and guess.
