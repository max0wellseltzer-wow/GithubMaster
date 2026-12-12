# brain_2, the forgetting brain: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: meiosis, halving the parent to its essentials.
Pressure: the parent only grows. `_archive/` is "never deleted", `_lineage.md` is append only, `ideas/` holds 30 seeds
and `library/` 58 MB. Its own seed `ideas/2026-10-31_what-forgetting-costs.md` says it: nothing prices forgetting.

What is different, constitutionally:
1. **It has a budget and keeps it.** At most 30 live notes and 120,000 bytes in `live/`. Both numbers are in
   `forget.py` and here, and here wins if they differ.
2. **Forgetting is an act, not an accident.** Over budget, the least-read note goes first, then the oldest. Reads are
   counted from the parent's `note_reads.json`, which records what sessions actually opened, not what anyone meant to.
3. **A shed note leaves an epitaph, not a copy.** One line in `compost.md`: its path, its size, how often it was read,
   its first line. Git and the parent still hold the content; brain_2 holds the lesson that it was not missed.
4. **It advises the parent, and touches nothing of the parent's.** `forget.py diet` names what `brain/` could shed,
   never-read and old, by bytes. The parent decides; brain_2 shrinks only itself.
5. **It is measured by what it weighs.** `forget.py status` prints live notes and bytes. If that number does not go
   down when more is offered than fits, brain_2 has failed its one job.

Genes kept from the parent: one note per file, plain wording, nothing requires Max, nothing of the parent's is moved.
How to know it worked (stated before trying): offer every top-level seed in `brain/ideas/` to `forget.py admit`;
afterwards `live/` weighs less than what was offered and `compost.md` names every note it shed, with the read count
that condemned it.
