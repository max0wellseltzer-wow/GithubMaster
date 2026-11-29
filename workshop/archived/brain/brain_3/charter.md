# brain_3, the doubting brain: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: conjugation, one capability passed in laterally
from the repo's own habit of receipts (`shared/*.chain.jsonl`, `plans/card_audit.py`) into memory.
Pressure: nothing in the parent checks a note against the world. `sleep.py` finds what is said twice and what points
nowhere, then "Max answers each item". A memory whose only error-detector is Max is wrong exactly as long as he is busy.

What is different, constitutionally:
1. **A claim it cannot check is marked, not believed.** Every run writes `doubts/<date>.md`, one line per claim:
   WRONG, RIGHT or UNCHECKED, with `file:line`. There is no fourth state and no silent acceptance.
2. **It checks mechanically, and only what a machine can check.** A backticked path that does not exist. A file a
   note calls a backup or copy that is empty. A count ("36 in ideas/", "N tracked files") that no longer matches. A
   date in the future. A "Next:" line in a note nobody has touched for 14 days. It does not judge sense or taste.
3. **It asks nobody.** No item waits for a human yes. A WRONG is a fact about the note, printed; what to do about it is
   someone else's act, witnessed elsewhere.
4. **It doubts the parent first, then itself.** The default subjects are the parent's `CONTEXT.md`, `CLAUDE.md`,
   `_me/*.md` and the top-level seeds; its own `charter.md` is always in the list, so it cannot exempt itself.
5. **It keeps only doubts, never copies.** No note of the parent's is duplicated here. The doubts files are small and
   dated, and an old one may be deleted once every WRONG in it is RIGHT or gone.

Genes kept from the parent: plain wording, `file:line` receipts, nothing requires Max, nothing of the parent's is moved.
How to know it worked (stated before trying): on its first run against the parent it finds at least one WRONG claim
that no human reported, with `file:line`, and the same run against its own charter finds none.
