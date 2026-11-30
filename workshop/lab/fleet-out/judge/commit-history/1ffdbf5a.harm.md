I checked the report against the code, looking only at what would break if its proposed changes were applied.

## What would be applied

The report proposes no code edits. It reads the commit and offers only one thing to apply: the **Changelog line** (`1ffdbf5a.md:20`). Applying it would change text in a changelog and nothing else, so **no caller or code path can break**. The places the report describes still match the source:

- `whole_sessions` is called only by `rent_sides(..., sessions=True)` (`workshop/bench/benchGHM.py:1970`) and by `odds_selftest` (`:2087`). `odds()` asks for sessions (`:2038`).
- `rent()` still calls `rent_sides(rows)` without `sessions` (`:2140`), so it keeps the per-phase key and its `phase` label. Nothing in the commit changes what `rent()` gets.
- The merged row sets `helpers_usd` to 0.0 and adds `all_cost(row)` into `cost_list_usd` (`:1953,1957`). `odds()` then takes `all_cost` of that merged row (`:2037`). The report says this avoids counting helper cost twice. That depends on what `all_cost` does, and I did not read it. NOT CHECKED.
- Whether the rest of the repo calls `rent_sides` or `whole_sessions` positionally, or relies on how `rent_sides` behaved before: NOT CHECKED, because I only read lines 1925–2143.

## Where the changelog line would be wrong

The changelog would be wrong rather than broken. The line says the commit "added the cs-long-five experiment preset … **and its exam/usage rows, with no difference shown**." But the report itself:

- says it couldn't find any `cs-long-five` rows in `usage.txt` or `exams.txt` (`1ffdbf5a.md:10`);
- notes that the preset still says "not measured yet". I confirmed this at `loadout/presets/experiments/cs/cs-long-five.json:3`. Its `judged` block (`:47-58`) also has no entry for `breaker.trip`, `loop.cycle`, `trim.same`, `savepoint.prompt` or `bisect.gallop`.

So applying the line as written would put a measurement result into the record that the report couldn't find. It would also contradict the preset's own description. The line also leaves out two things the report flags:

- `rent()` and `--odds` now count runs differently (`:2140` against `:2038`). Anyone comparing the two reports needs to know that.
- The `ledger.py` change (+22/−9) isn't mentioned at all.

## Small accuracy check

The report's citations held up when I checked them. These line numbers are correct: `SESSION_WRITE_S` at `:1929`, the reset condition at `:1952`, the selftest values (`0.3333`, `2 / 2`, 4 sessions, cost 6.06) at `:2078-2093`, and the docstring wording at `:2033-2034`.

**Fix needed:** make the changelog say only what can be shown, for example "cs-long-five preset added (not yet measured)". Alternatively, find the rows first. Also add that `rent()` still counts each phase on its own.

VERDICT: 3 fix
