---
name: note-lineage-trace
description: Traces a note's origin through brain/_lineage.md and the notes it cites. Use this whenever Max asks where an idea came from.
---

# note-lineage-trace

1. Grep brain/_lineage.md for the note or skill.
2. Follow its parents to their records.
3. Use git log --follow on the note for renames.
4. Print the chain and the weakest grade in it.

Parents: lineage-ledger (append-only birth record) x ship-of-theseus (which lines survive) x GRADES inheritance

Status: Method only: not yet tested on this project.
