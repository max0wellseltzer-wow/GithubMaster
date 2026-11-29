# brain_6, the liar: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: mutation, of the one gene every memory holds
sacred: that what it writes is meant to be true.
Pressure: brain_3, the doubting brain, reports 72 WRONG claims in the parent, and nobody knows how many it missed. A
detector whose recall is unmeasured is a comfort, not a check. The only way to measure recall is a note whose lies are
known in advance.

What is different, constitutionally:
1. **Every note it writes is false on purpose, and it knows exactly where.** `lie.py plant` takes a real note of the
   parent's and changes a known number of things a machine could catch: a count, a date, a path. The lied copy goes
   to `lies/`, the answer key beside it, and the key's sha256 is written into the copy's first line before any
   detector sees it, so the key cannot be fitted to the result.
2. **It is never read as memory.** Nothing in `lies/` is indexed by `brain/ask.py` (it lives outside `brain/`), and
   every lied copy starts with a line saying it lies. A liar that could be mistaken for a witness is sabotage.
3. **It exists to score others.** `lie.py score` runs `brain_3/doubt.py` on the lied copy and reports recall (planted
   lies found) and the false alarms (WRONG lines that were not planted, which may be the original note's own
   faults). The number is about the doubter, never about the parent note.
4. **It lies only in ways it can name.** Counts, dates and paths today. It does not lie about meaning, because it
   could not then say whether the detector should have caught it.
5. **It keeps its lies.** A scored lie file is kept with its score, so the doubter's recall can be tracked as the
   doubter changes. Nothing is deleted; `lies/` is small by construction (one file per run).

Genes kept from the parent: plain wording, a receipt for every claim, nothing requires Max, nothing of the parent's is moved.
How to know it worked (stated before trying): planting 8 lies in a copy of `brain/CONTEXT.md` and scoring yields a
recall between 0 and 1 with the misses named by line, and the lied copy's first line carries the key's sha256.
