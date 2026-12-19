## What would break if the change were applied

**No code would break.** The only change the report proposes is a block of documentation text, the "Proposed card" at `workshop/lab/fleet-out/card-check/loadout_applyGHM.py.md:40-44`. It doesn't touch `loadout/applyGHM.py` or any file that calls it, so no caller can be affected. It doesn't rename a function, add or change a flag, or change what gets written to `config/stack.txt`.

### Does the card match the code?
If the card replaced or added to the README entry, a wrong card would mislead people. I checked its claims against the file:

- **Symbols:** all 17 functions it lists are in the file: `stacks_here` :67, `how_many` :71, `read_stack` :75, `meant_for` :87, `says` :97, `needed` :103, `installable` :113, `where` :120, `piece_named` :129, `chosen` :140, `remember` :157, `lineup` :171, `plan` :183, `guide` :196, `choose` :217, `main` :236, `selftest` :299. It names none that aren't there.
- **Constants:** `G` :54, `STACKS` :55, `RECORD` :60, `ME` :61, `NOTED` :62, `NOTE` :63, `MAP` :64. All correct.
- **Flags:** `--with`, `--without`, `--plan`, `--install-tools` and `--owner` are argparse options (`loadout/applyGHM.py:241-245`). `--selftest` isn't an argparse option. It is checked in `sys.argv` before `main()` runs (`:370`). The card lists it alongside the others, which is harmless, but it isn't reachable through `main(argv)`. Code that calls `main([... "--selftest"])` would hit an argparse error. As far as I saw, nothing does that. The other callers were NOT CHECKED.
- **Behaviour claims:** "plan printed first" (:273), "runs each piece's install.py in order" (:288-289), "records stacks plus with/without" (:157-168, :293), "run with nothing prints the guide" (:250-253), "at a terminal asks, otherwise refuses" (:261-269) and "`--install-tools` through readyGHM" (:276-281) are all accurate.
- **One gap in "Run with only a folder, it updates":** this is only true when the folder already has a record. With no record, `main` falls through to asking or refusing (:260-269). The card's next sentence covers that case, so it isn't wrong.

### Where the card would go
- **The report doesn't name a destination.** "Applying" the card therefore has no defined target, and someone still has to pick one before it can be done.
- **It may not stick if written into the real card system.** The report says that system is `graphify-out/fractal-cards.db`, rebuilt from the graph and never committed. `loadout/kits/find/fractal/fractal.base/install.py:8-9` confirms this. A hand-written card placed there would presumably be overwritten at the next rebuild. NOT CHECKED: `fractal.py`, the rebuild logic.
- **It would be oversized as a table row.** Pasted into the `README.md:99` table row, the paragraph would make the row very long. That's a style problem, not a break.

### Not checked
- The report's README citations (`README.md:99`, `:132`, `:199-223`). I didn't open `README.md`.
- Whether any tool parses card text in a fixed format that this paragraph would fail to match.
- Other files that import `applyGHM` and call its functions. Only `readyGHM` is referenced, at :276.

Applying the card as written breaks nothing, and its symbols, constants and flags match the file. Two small issues: it doesn't say where it should go, and it lists `--selftest` as a normal flag when it is handled before argparse.

VERDICT: 4 keep
