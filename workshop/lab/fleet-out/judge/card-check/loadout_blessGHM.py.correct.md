I checked every path:line the file cites in `loadout/blessGHM.py`, `23-hard.md`, `22-cards.md`, `README.md`, `loadout/README.md`, `fractal.base/install.py` and `GRAPH_REPORT.md`. Almost every claim holds. I found no false claims of substance, only two small citation errors and one check the agent could have finished.

## Errors found

1. **Misquoted docstring (line 33 of the answer).** The answer quotes `blessGHM.py:10` as "applied by --apply removes it from the repo's shared settings". That joins two lines. Line 9 says "(applied by --apply)" for ON (`loadout/blessGHM.py:9`). Line 10 says "(--apply removes it from the repo's shared settings)" for KEPT-OFF (`loadout/blessGHM.py:10`). The point the answer makes is still correct: caps.kept is KEPT-OFF and has `None` as its action (`loadout/blessGHM.py:109-112`). Only the quote is wrong.
2. **Wrong line for "caps -5%" (line 38 of the answer).** The answer cites `22-cards.md:28`. The text "-5% read/output caps" is on `22-cards.md:29`. The "-65% against the stack's -72%" figure is on `22-cards.md:31`, as cited. A smaller slip of the same kind: "+13%" is on `22-cards.md:29`, while the answer cites `:30` (`:30` only names USE_API_CONTEXT_MANAGEMENT). `:48` does have both +13% and +25%.
3. **A check the agent left open but could have finished (line 42 of the answer).** It marks "with 4 tools -77%" and "bg -83%" as NOT CHECKED. `22-cards.md` is only 70 lines, and I read all of it:
   - "-83%" does not appear anywhere in it. The bg.never receipt (`blessGHM.py:107`) points to a number that is not in the file it names.
   - "-77%" appears only at `22-cards.md:18`, for the "wild stack (Bash only, replaced system prompt)". That is not "lean rule with 4 tools". So the rule.lean receipt (`blessGHM.py:97`) is not supported as written.

   The answer said NOT CHECKED rather than claiming anything, so it isn't false. It just missed two real faults in the receipts.

## Claims that check out
- "Blessings (12)", the four kinds and the names: `23-hard.md:52-54`. 12 tuples at `blessGHM.py:85-124`, with the cited lines 86, 89, 92, 96, 100, 103, 106, 109, 113, 116, 119, 122.
- Three blessings have no apply step (caps.kept, gate.envsafe, meter.right), and `apply` skips them: `blessGHM.py:112,121,123,134`.
- `--apply` writes more than `settings.json`:
  - `.claude/rules/lean.md` (`:99`)
  - the hook copies (`:69-71`)
  - `dupes_hooks.fix` (`:115`), which the docstring ties to `settings.local.json` (`:14`)
- `--selftest` and exit 1 if any blessing is MISSING: `:5,171-172,179-181`. The command form: `:173-175`.
- The deny.unused mismatch is real: `UNUSED` has no Artifact (`:34`), while the receipt cites Artifact -10% (`:87`, matching `22-cards.md:39`). The selftest sets up a deny on Artifact (`:149`).
- The other receipt matches are correct: `22-cards.md:28-29`, `:58` (3,596 bytes), `23-hard.md:20-23` (-47% to -56% is 9 points, and -56% on both arms), `23-hard.md:46` (twins).
- The hooks.twins note: `23-hard.md:56` and `blessGHM.py:114`.
- `README.md:93-110`: the GHM table has no row for blessGHM.py.
- `loadout/README.md` lists programs only and does not mention blessGHM.
- `GRAPH_REPORT.md:1-20` does not mention it.
- The fractal cards are kept in `graphify-out/fractal-cards.db` (`fractal.base/install.py:8`).
- The proposed card is accurate ("the 9 with an apply step").

## NOT CHECKED
- `workshop/maps/PIECES.md` and `CONSTITUTION.md` (whether either mentions blessGHM).
- What `dupes_hooks.fix` actually does.
- The current HELD/MISSING state of the repo.

VERDICT: 4 keep
