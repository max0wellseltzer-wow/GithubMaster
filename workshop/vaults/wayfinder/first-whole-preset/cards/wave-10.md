# Wave 10: lab, straight experiments

Index and legend: `../19-the-hundred-cards.md`. A lab piece never enters a preset; it is promoted to another
family only by a receipt.

### 091 `lab.codebook`
- asks: does a glossary loaded once make everything after it shorter?
- runs: the project's coined terms (OPS terms, the repo's own words) as one cached file; what Claude writes for Claude uses them.
- costs: the glossary at every start, under a byte budget.
- rests on: language assignment 8; system 7; the codebook layer (the contract is Max's to approve).
- floor: a fresh reader recovers 18 of 20 packets.
- dies if: real token counts are not lower than plain sutra once the glossary's own cost is added.

### 092 `lab.deltacheck`
- asks: does a packet use a term the codebook lacks?
- runs: a checker: every coined term in a packet must be in the codebook, or the packet is refused.
- costs: one script run a packet.
- rests on: system 7.
- floor: plain English words are never flagged.
- dies if: 091 dies.

### 093 `lab.sutrafilter`
- asks: can sutra be applied by code and not by asking?
- runs: a filter with fixed rules rewrites packets, briefs and cards; never what Max reads. Counted with card 008.
- costs: one script run a packet.
- rests on: language assignment 7; F11 (38% real; about 40% is the ceiling for any notation).
- floor: card 056's check line still passes after the rewrite.
- dies if: it saves under 15% real tokens, or a fresh reader misreads one packet in 20.

### 094 `lab.lex`
- asks: can one coined word stand for a state a session keeps describing?
- runs: a small word list (`deadclaim`, and others from LEX) with one-line meanings in the codebook.
- costs: its lines in the codebook.
- rests on: language assignment 9.
- floor: a fresh reader gives the meaning for 9 of 10 words.
- dies if: the words cost more real tokens than the phrases they replace (card 008 decides).

### 095 `lab.glyph`
- asks: does bulk reference prose survive as an image?
- runs: sutra-glyph for that one job, with a check that holds the ratio under 2.5 text tokens an image token.
- costs: image tokens in place of text.
- rests on: language assignment 10; F11; S19.
- floor: exact read-back of 20 planted facts.
- dies if: one planted fact is read wrong.

### 096 `lab.cagewright`
- asks: does banning the obvious design give a better piece?
- runs: the Cagewright harness as a design step for the second hundred. A checker holds a BINDING block to its form: a named KILL, at most three restrictions, an ANCHOR that is the piece's proof (selftest, floor, kill test).
- costs: none on a workspace. A design step.
- rests on: harness `create/cagewright.md`.
- floor: the anchor is never a target of a restriction.
- dies if: caged pieces earn receipts no more often than uncaged ones, over 20 pieces.

### 097 `lab.evo`
- asks: can presets be bred by code under honest fitness?
- runs: a preset is a genome and its pieces are genes; crossover and mutation by script (Max's `cross-breed` tool does the crossing); fitness is the billed total on a held-out sheet; every genome is counted (card 074); a run on noise (card 004) rides beside it.
- costs: the bench runs, with the budget written before it starts.
- rests on: harness `create/evo.md`. The contest's `cross-*` and `heir-*` presets are this, done by hand.
- floor: the holdout sheet is opened once, at the end.
- dies if: the noise run crowns a winner: then the gate is fixed and no winner ships.

### 098 `lab.panel`
- asks: which lever did this preset forget?
- runs: a panel of slots for a preset (start, reads, tool output, turns, cache, memory, output, routing, proof, lifecycle); `panel.py <preset>` prints each slot as filled, or empty on purpose, or forgotten.
- costs: none.
- rests on: harness `create/inspiration-library.md`, P1: an empty slot is a forgotten component.
- floor: it reports; it does not fail a preset.
- dies if: every existing preset reads "forgotten" in the same slots and nobody fills them.

### 099 `index.sugram`
- asks: can notes be stored short and still be found by their full meaning?
- runs: notes kept in sutra on disk; the search index holds their expansion.
- costs: index size only.
- rests on: bred child `sugram` (prior art: doc2query).
- floor: a note is found by plain-English queries as often as its uncompressed twin.
- dies if: found less often.

### 100 `index.words`
- asks: is a pointer easier to carry as two words than as hex?
- runs: chunk names from a word list chosen so that no two are close in spelling.
- costs: none.
- rests on: bred child, word-named chunks.
- floor: no two live chunks share a name.
- dies if: a word name costs more real tokens than eight hex characters (card 008 decides).
