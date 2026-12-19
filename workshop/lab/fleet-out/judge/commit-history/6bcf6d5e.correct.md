## Claim check: `workshop/lab/fleet-out/commit-history/6bcf6d5e.md`

No claim I checked is false. Two citations are imprecise, and one risk is presented as new when it is not.

**Confirmed claims**
- The `cs-long-five` description says "lean-long plus breaker.trip, loop.cycle, trim.same, savepoint.prompt and bisect.gallop" and "not measured yet" (`loadout/presets/experiments/cs/cs-long-five.json:3`). Those five pieces are at `:23-27`.
- The cs-long-five haiku rows at `workshop/bench/exams.txt:994,996,998,1000,1002` score 1,1,1,1,0, which is 4/5. The lean-long rows at `:993,995,997,999,1001` score 1,0,1,1,1, which is also 4/5. "A tie so far" is correct.
- The cx-ceiling row reads 0/1 right, 28,967,575 tokens, 2779 s, $5.02 (`exams.txt:1022`).
- The four `compact-exam.toml 6aa7b1521c09` arms are in the order cx-ceiling, cx-memory, cx-keep, cx-plain (`exams.txt:1022-1025`). The `sq-fix` rows follow them (`:1026`).
- The 13:30 row (`:1025`) comes right before the 03:27 sq-fix row (`:1026`). The last sq-fix row is 07:03 (`:1040`), so "03:27–07:03" is correct.

**Imprecise or overstated claims**
1. **Line range too short (citation is incomplete, not false).** The report cites the sq-fix runs as `exams.txt:1022-1029`. They actually run from `:1026` to `:1040`, so the range leaves out 11 of the 15 sq-fix rows.
2. **The time-order problem is not new.** The report says the merge leaves rows out of time order. That is true for `:1025`→`:1026`, but the file was already out of order before this merge:
   - `:1002` is 2026-11-30T16:32 and is followed by `:1003` at 2026-11-30T07:29.
   - `:1040` is 2026-11-30T07:03 and is followed by `:1041` at 2026-11-25T06:08.

   So nothing could have relied on the file being sorted by time, and the risk should not be pinned on this merge.

**NOT CHECKED**
- The cx-ceiling phase-10 row in `usage.txt` with `"stop": "max_turns"` and `"hooks_ms": null`. The report gives no line number, and I did not find that row.
- The `benchGHM.py` +57 and `ledger.py` +22 line counts. They come from a diff I could not see.
- That both sides of each conflict were "at the same spot", and that `usage.txt` has no conflict markers left.

VERDICT: 4 keep
