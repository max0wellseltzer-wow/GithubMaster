I checked every path:line the file cites. Each one says what the file claims, except one point I could not confirm.

**Checked and true**
- **`whole_sessions()`** turns one session's turns into one row. It sums `all_cost`, and the session is RIGHT only if every turn is (`workshop/bench/benchGHM.py:1932-1960`, see :1953, :1957-1959).
- **`rent_sides(..., sessions=False)`** calls `whole_sessions` when `sessions` is set (`benchGHM.py:1963,1970`). `odds()` passes `sessions=True` (`:2038`).
- **The quoted docstring** "each turn stood as a question of its own… up to six times over" is at `:2033-2034`. The "one draw… not six" reasoning is at `:1936-1937`.
- **The selftest** needs a six-turn task, two runs a side, to give "1" question, "2 / 2" runs, chance "0.3333" and "not shown yet" (`:2078-2086`). Its docstring says twelve turns a side "would have been" called (`:2071-2072`).
- **The preset** description says "not measured yet" (`loadout/presets/experiments/cs/cs-long-five.json:3`). The five pieces are at `:23-27`. The `judged` block (`:47-58`) has no entry for any of the five.
- **`usage.txt`:** lines 7520-7521 are `t24-ledger` rows dated 2026-11-28, and line 7522 is empty (`workshop/bench/usage.txt:7520-7522`).
- **`exams.txt`:** lines 1210-1229 end on 2026-11-28 with no `cs-long-five` arm (`workshop/bench/exams.txt:1210-1229`).
- **The 10-second window** is set at `:1929`. It is measured from `began`, the first row's time, not from the previous row. A row whose `t` can't be read (`at is None`) starts a new session (`:1952`).
- **`rent()`** calls `rent_sides(rows)` without `sessions` (`:2140`).
- **The merged row** is built as `{**row, ...}`, so it keeps the first row's `t` and `repo`, and `helpers_usd` is set to 0.0 (`:1953`).
- **`ledger.py`:** the `#<phase>` suffix is at `ledger.py:15,135`, with its selftest at `:209-210`. The `PermissionError` handling and the CI comment ("88 of 100 rows kept") are at `:87-92`, with its selftest at `:231-244`. The file correctly marks these as possibly part of the commit, NOT CHECKED against the diff.

**Unsupported**
- **Why `helpers_usd` is set to 0.** The file says it is because helper cost is already added through `all_cost` (`:1957`). That line only shows `one["cost_list_usd"] += all_cost(row)`. I did not find where `all_cost` is defined, so I can't confirm it includes `helpers_usd`. NOT CHECKED.

**Not a false claim, but worth noting**
- The changelog line says the commit added "its exam/usage rows, with no difference shown". That repeats the commit title, but the file's own findings say those rows couldn't be found and the preset still says "not measured yet". The changelog states it more firmly than the file's evidence supports.

**False claims found:** none.

VERDICT: 4 keep
