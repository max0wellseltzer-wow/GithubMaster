type: experiment
status: open
blocked-by: none

## Question

Which tools and calls do the bench's permission denials hit, and does any repeat? (record them in the usage row first)

The bench row (`workshop/bench/benchGHM.py`, the usage row writer) records the denied tool name and whether the
same call repeated; then count. Round 2 killed a denial gate (NO_STRAND): the rows hold counts, not causes, and a
refusal already stops the call.

## Notes so far

- 2026-12-04: the recording half is built. `benchGHM.py` rows now carry `denied` (denials by tool name) and
  `denied_again` (same tool, same input as an earlier denial in the run), from the session's own
  `permission_denials`; `denied_selftest` runs in `benchGHM.py --selftests`. Rows before this carry the count only.
  What is left: bench runs, then count. A gate is worth designing only if `denied_again` is often above 0.

## Resolution

Dropped with 03, Max 2026-12-05. The recording half (benchGHM denied()) is built and selftested; no bench run counted it.

## Reopened 2026-12-19 (Max: "Do what you would")

Reopened as a count only. Its reason for closing ("dropped with 03") lapsed: 03 itself was reopened, measured and
decided on 2026-12-06. No new runs and no new code: the recording half above runs on every bench run, so rows from
runs made for other reasons fill `denied_again`. As of today no stored row carries `denied` or `denied_again`
(searched `workshop/`). A gate is designed only if `denied_again` is often above 0; otherwise this closes as
NO_STRAND with the count. Hint, not a measurement: one cloud session (2026-12-19) saw the same `git add` refused
several times in auto mode.
