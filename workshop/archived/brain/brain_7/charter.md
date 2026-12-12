# brain_7, the bookmaker: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: meiosis, keeping one chromosome only: the dated
promises, and discarding every sentence that cannot be settled by a calendar.
Pressure: the parent is full of futures ("its score comes about 2026-11-03", "a verdict needs 20 scored seals, about a
month", "Next: ...") and nothing ever comes back to say whether they happened. A memory that never settles its bets
cannot know how well it predicts, and Autotrade is a project whose whole product is predictions.

What is different, constitutionally:
1. **It holds nothing but bets.** A bet is a sentence in a parent note that names a date or a horizon and a thing
   that should be true by then. `bet.py extract` pulls them with `file:line`; nothing else is kept.
2. **The calendar is the judge.** Each bet is PENDING until its date passes, then DUE. A DUE bet whose claim names a
   path is settled by whether that path now exists (WON or LOST). A DUE bet that names no checkable thing stays
   UNSETTLED, and says so; brain_7 never settles a bet by opinion.
3. **It writes the ledger once per run and never edits a row.** `bets/<date>.tsv`, one row per bet, with its status
   that day. Yesterday's ledger stays, so the drift of a bet from PENDING to DUE to WON is visible across files.
4. **It counts.** The last line of every run is the tally: pending, due, won, lost, unsettled. If unsettled grows
   faster than won plus lost, the parent is writing promises in a form no machine can check, and that is the finding.
5. **It asks nobody and moves nothing.** A LOST bet is printed, not fixed.

Genes kept from the parent: plain wording, `file:line` receipts, append only, nothing requires Max.
How to know it worked (stated before trying): on `brain/CONTEXT.md` and `brain/ideas/*.md` it extracts at least five
dated bets, at least one is DUE today, and at least one DUE bet is settled WON or LOST by a path check rather than left
UNSETTLED.
