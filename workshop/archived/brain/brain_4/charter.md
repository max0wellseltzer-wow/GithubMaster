# brain_4, the reflex: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: graft, the parent's `ask.py`, `hotspots.py`,
`DECISIONS.md` and the projects' `errata.md` grafted onto one new root: the moment an agent's hand is on a file.
Pressure: the parent is a library nobody consults under pressure. Its pulse speaks at session start, when nothing is
yet at stake, and every line it prints there is paid in every session (token audit 2026-10-30). Mid-task, when a
ruling or an erratum would save a mistake, nothing speaks.

What is different, constitutionally:
1. **It speaks only when a hand reaches for it, and never at session start.** No hook, no pulse line, no cost while
   idle. `reflex.py PATH` is the whole interface.
2. **Eight lines, then silence.** Each line at most 160 characters. If the best it has does not fit, the rest is
   left out, not squeezed in. A reflex that lectures is a library again.
3. **It answers about the thing in hand.** Given the file being edited or an error line, it returns: the rulings in
   `DECISIONS.md` that touch it, the errata of its project that name it, its rank among the hotspots, and the one best
   passage in the parent brain. Nothing about anything else.
4. **It owns no notes.** Everything it says is read live from the parent, the decisions and the errata, so it can never
   drift from them, and it has nothing to forget. `ideas/` is for what a reader thought after a reflex, nothing more.
5. **It is timed.** Under 3 seconds on this repo or it is broken, because a slow reflex is not used.

Genes kept from the parent: plain wording, `file:line` and D-number receipts, nothing requires Max, it moves nothing.
How to know it worked (stated before trying): on the top hotspot file it returns at most 8 lines in under 3 seconds,
and at least one of them is a ruling or an erratum a careful editor of that file would want to know.
