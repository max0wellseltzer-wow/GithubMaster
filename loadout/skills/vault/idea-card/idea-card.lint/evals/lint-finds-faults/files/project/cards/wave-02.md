# Wave 02

### 001 `ledger.run`
- asks: where is the record?
- runs: one command that appends a line to the ledger file.
- costs: 0 bytes per request, ~50 tokens per use.
- rests on: the ledger file exists.
- floor: no line is lost.
- dies if: a session answers faster without the ledger, over 10 runs.

### 002 `memory.x`
- asks:
- runs: shows the notes that mention a word.
- costs: ~30 bytes per request, ~120 tokens per use.
- rests on: the notes folder is indexed.
- floor: never misses a note that contains the word.
- dies if: users like it more than the old search.

### 002 `memory.y`
- asks: a word.
- runs: lists the notes that link to a given note.
- costs: ~25 bytes per request, ~80 tokens per use.
- rests on: the link index exists.
- floor: lists every linked note, none twice.
- dies if: the link list differs from a grep of the notes on 5 of 10 notes.
