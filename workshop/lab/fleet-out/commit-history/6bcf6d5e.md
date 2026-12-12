**Summary:** This merges `origin/master` into the `fix106` branch. The two benchmark log files conflicted, and the fix was to keep the rows from both sides.

**What changed and why**
- **The two conflicts:** in both `exams.txt` and `usage.txt`, each side had added rows at the same spot. Both sets were kept: the four `compact-exam.toml 6aa7b1521c09` runs (arms cx-ceiling, cx-memory, cx-keep, cx-plain) come first, then the `sq-fix` worktree runs (`workshop/bench/exams.txt:1022-1029`).
- **Brought in from master:** a new preset, `cs-long-five`. It is lean-long plus five extra pieces: `breaker.trip`, `loop.cycle`, `trim.same`, `savepoint.prompt` and `bisect.gallop` (`loadout/presets/experiments/cs/cs-long-five.json:3`, `:23-27`). Benchmark rows that compare it with lean-long are also in the logs (`workshop/bench/exams.txt:993-1002`).
- **Also in the merge:** changes to `benchGHM.py` (+57/−?) and `ledger.py` (+22/−?). NOT CHECKED: the diff only shows the two conflicted files, so I don't know what these changes are.

**Risky or half-done**
- **Rows out of time order in `exams.txt`:** the 03:27–07:03 `sq-fix` rows now sit after the 13:30 row (`workshop/bench/exams.txt:1025-1026`). Anything that assumes the file is sorted by time, such as "latest run" logic, could pick the wrong row. NOT CHECKED whether `benchGHM.py` relies on that order.
- **Stale preset description:** `cs-long-five.json:3` still says "not measured yet". The log already has five cs-long-five haiku runs at 4/5 right (`exams.txt:994,996,998,1000,1002`), against 4/5 for lean-long in the same round (`:993,995,997,999,1001`). That is a tie so far, and the description hasn't been updated.
- **The cx-ceiling run did badly:** 0/1 right, 28,967,575 tokens, 2779 s, $5.02 (`exams.txt:1022`). Its phase-10 row in the diff shows `"stop": "max_turns"` with `"hooks_ms": null`. This is a recorded result, but nothing in the merge follows up on it.
- **`usage.txt`:** the conflict was resolved by keeping both sides, as far as the diff shows. But the diff I was given is cut off, so NOT CHECKED that the whole file holds valid JSON on every line with no conflict markers left.

**Changelog line**
`Merge master into fix106: add cs-long-five experiment preset, benchGHM/ledger updates; resolve bench log conflicts by keeping both sides' runs.`
