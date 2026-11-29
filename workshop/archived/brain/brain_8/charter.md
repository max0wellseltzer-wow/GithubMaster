# brain_8, the quorum: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: pollination, the parent's lineage discipline
broadcast across every sibling branch at once, with one new rule: nothing pollinates alone.
Pressure: on 2026-11-05 eleven sessions worked on the brain at the same time, each appending its own lines to
`brain/CONTEXT.md` and `brain/_lineage.md` on its own branch. The parent will believe each line the moment it lands.
Today one of those lines (this session's, about two empty backup files) was half wrong, and three other sessions had
copied it within ten minutes. A memory with eleven writers needs a rule for when a thing becomes true.

What is different, constitutionally:
1. **It believes nothing said once.** `quorum.py` fetches every `claude/*` branch, takes the lines each one added to
   `brain/CONTEXT.md` and `brain/_lineage.md` beyond main, and keeps only claims whose rare words appear in the
   additions of at least two branches. A claim with one witness is listed as LONE, never as fact.
2. **It names its witnesses.** Every quorum claim carries the branches that made it. Agreement between branches that
   copied each other is still agreement; brain_8 cannot tell the difference, and says so in its header.
3. **It writes nothing into the parent.** The quorum lives in `quorum/<date>.md`. If a session wants a quorum claim
   in the parent, that is its act, witnessed elsewhere.
4. **It is cheap on purpose.** Shallow fetches, one per branch, capped; a branch that cannot be fetched is listed as
   UNREACHED, not skipped silently.
5. **It expects to be wrong about what matters.** Quorum is a filter for repetition, not truth: eleven sessions can
   repeat one mistake. The header of every quorum file says this in one line.

Genes kept from the parent: plain wording, receipts (branch names), nothing requires Max, nothing of the parent's is moved.
How to know it worked (stated before trying): on today's sibling branches it reaches at least five, finds at least one
claim with two or more independent witnesses, and lists at least one LONE claim, with the empty-backup claim appearing
with its witnesses named.
