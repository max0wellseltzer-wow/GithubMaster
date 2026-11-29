# Recipe: chart a wayfinder map

**Use it:** the work is too big for one session, or many sessions will share it, or it ends in a preset or a
decision that needs many questions answered first.
**Why:** the first whole preset (`lean-long`) was built this way over 23+ tickets and many sessions; each session
picked the next ready ticket instead of re-deciding the plan.

## Steps

1. `python -B workshop/build/makeGHM.py map <slug> "<where it ends>"` makes `workshop/vaults/wayfinder/<slug>/MAP.md`
   and adds its row to `wayfinder/VAULT.md`.
2. Write the Destination in MAP.md: what is true when done, and how anyone checks it.
3. One question per ticket: `makeGHM.py ticket <slug> <ticket-slug> "<question>" --type <type> [--blocked-by 1,2]`.
   | Type | Means |
   |---|---|
   | `grilling` | ask Max; record his exact words and the date (recipe: grill-and-quote.md) |
   | `research` | read and report, with where each fact is |
   | `prototype` | build something small to learn, then say what was learned |
   | `task` | do a known job |
   | `brief` | a whole assignment for another session (recipe: brief-another-session.md) |
   | `experiment` | bench arms, the result pre-registered first (recipe: bench-arms.md) |
   | `spec` | a list of cards to build in waves (recipe: waves-of-cards.md) |
4. `makeGHM.py frontier <slug>`: the tickets that are open and whose blockers are closed. Work only those.
   Claim one first: edit its `status:` line to `claimed by <session>`.
5. Write the answer under `## Resolution`, with where its proof is. Then
   `makeGHM.py close <slug> <NN> "<one-line decision>"`: status goes to closed, the line goes to Decisions so far.
6. Check the map now and then: `python -B workshop/build/lookGHM.py map-check <slug>`. A FAULT breaks frontier
   (a blocker that is no ticket, a loop); a note makes the map harder to read (two tickets on one number, a
   status word frontier does not read, a page with no head lines).
7. Done: the preset goes into `loadout/presets/`; the map moves beside it (Max, 2026-11-22).

## Real example

`workshop/vaults/wayfinder/first-whole-preset/MAP.md`: Destination, Notes (what Max settled while charting),
Decisions so far (one line per closed ticket). `REPEAT.md` beside it says how to repeat that way of working.
