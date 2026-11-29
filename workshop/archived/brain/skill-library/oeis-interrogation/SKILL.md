---
name: oeis-interrogation
description: Query OEIS for a computed integer sequence and sort the hits into same sequence, shifted, or coincidental. Use this whenever a script yields at least eight integer terms of a sequence.
---

# oeis-interrogation

1. Save the terms with their starting index in a file under the working folder.
2. Run `python ../protocol-kit/scripts/pk.py oeis N1 N2 N3 ...` and open the printed URL.
3. For each hit compare terms beyond the ones you searched, then the offset, then the definition.
4. File the result as KNOWN, KNOWN-REDERIVED or NEW-TO-SEARCH and keep the exact query.

Parents: combinatorialist (recognizing counting sequences) x number-theorist (arithmetic sequences and offsets) x S6 bank sequences and query oracles

Status: Method using protocol-kit's commands; not yet tested on this project.
