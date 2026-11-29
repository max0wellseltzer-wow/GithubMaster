---
name: oeis-offset-mismatch
description: Check hits for an off-by-one offset before declaring that a sequence is unknown or known. Use this whenever an OEIS query returns a near match.
---

# oeis-offset-mismatch

1. Shift your terms by one in both directions and drop the first term, then re-query with `pk.py oeis`.
2. Compare the next five terms beyond those searched.
3. Compare the definitions in words.
4. Report match, shifted match or only prefix match.

Parents: rising-sequences (exact facts about permutation sequences) x combinatorialist (index conventions in counting) x S6 query outside oracles

Status: Method using protocol-kit's commands; not yet tested on this project.
