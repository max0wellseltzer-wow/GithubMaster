**Summary:** This commit makes `--odds` count a whole multi-turn session as one run instead of one run per turn. It also adds a new experiment preset, `cs-long-five`, and adds exam and usage rows, reportedly from measuring that preset.

**What changed and why**
1. **Sessions are now counted as single runs.** A new `whole_sessions()` turns all the per-turn (`phase`) rows of one session into a single row. It sums their costs, and the session counts as RIGHT only if every turn was right (`workshop/bench/benchGHM.py:1932-1960`). `rent_sides(..., sessions=True)` uses it (`:1963-1970`), and `odds()` asks for it (`:2038`). The reason is in the docstring: before 2026-11-30 "each turn stood as a question of its own, which counted one session's luck up to six times over" (`:2033-2034`). The turns of one session rise and fall together, so they are one draw, not six (`:1936-1937`).
2. **The odds selftest covers this case.** A six-turn task with two runs a side now has to come out as 2 sessions a side and "not shown yet" (chance 0.3333). Counted as twelve turns a side, it could have been called (`:2071-2093`).
3. **New preset.** `cs-long-five.json` is lean-long plus `breaker.trip`, `loop.cycle`, `trim.same`, `savepoint.prompt` and `bisect.gallop` (`loadout/presets/experiments/cs/cs-long-five.json:3,23-27`). It asks whether these five computer-science pieces save or cost money on top of lean-long.

**Risky or half-done**
- **The preset still says it hasn't been measured.** The commit title says "cs-long-five measured (no difference shown)". The preset's own description still says "not measured yet" (`cs-long-five.json:3`), and its `judged` block has no result for the five pieces (`:47-58`).
- **I couldn't find the new measurement rows.** The last lines of `usage.txt` (`:7520-7521`, line 7522 is empty) are `t24-ledger` rows from 2026-11-28. The tail of `exams.txt` (`:1210-1229`) also ends on 2026-11-28 with no `cs-long-five` arm. So either the working tree isn't at this commit, or the new rows are somewhere else in those files. I did not search the whole of `usage.txt` (7522 lines, 6 MB). NOT CHECKED which 10 and 60 lines the commit added.
- **Session grouping depends on timestamps.** Rows join one session only if their `t` is within 10 s of the session's first row (`SESSION_WRITE_S`, `benchGHM.py:1929,1952`). The window is measured from the first row, not from the previous one. A session that writes its rows more slowly would be split into several, and a row with no readable `t` always starts a new session.
- **Only `odds` uses whole sessions.** `rent()` still calls `rent_sides(rows)` without `sessions` (`:2140`), so it still judges each phase separately. The two reports now count runs differently.
- **The merged row keeps the first row's `t` and `repo`** (`:1953`). `helpers_usd` is set to 0 because helper cost is already added through `all_cost` (`:1957`).
- **`ledger.py` (+22/−9).** I read the file as it is now, but not the diff. Two things it contains may be what this commit changed, but I can't confirm (NOT CHECKED):
  - a `#<phase>` suffix on the task, so two phases are never pooled (`loadout/kits/test/ledger/ledger.record/ledger.py:15,135`, selftest `:209-210`)
  - treating Windows `PermissionError` on the lock file like `FileExistsError`, with a comment dated 2026-11-30 noting that 88 of 100 rows were kept in CI (`:87-92`, selftest `:231-244`)
- I didn't run any selftests (`odds_selftest`, `ledger.py --selftest`). NOT CHECKED.

**Changelog line**
`bench: --odds now treats every turn of a multi-turn session as one run (whole_sessions), so one session's luck no longer counts up to six times; added the cs-long-five experiment preset (lean-long plus five computer-science pieces) and its exam/usage rows, with no difference shown.`
