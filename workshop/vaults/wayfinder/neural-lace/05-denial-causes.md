type: experiment
status: closed 2026-12-19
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

## Resolution (superseded below)

Dropped with 03, Max 2026-12-05. The recording half (benchGHM denied()) is built and selftested; no bench run counted it.

## Counted 2026-12-19: NO_STRAND (Max: "Do what you would")

The 2026-12-05 drop rode on 03, which was then measured and decided anyway (2026-12-06), so the count was taken.
`benchGHM.py` `denied()` (line 1418) fills `denied` and `denied_again` on exam rows (`exam_ask`, line 1403). Rows on
master that carry the fields (old archived rows not searched): `workshop/bench/usage.d/00000000_legacy.txt`, the
2026-12-17 start-layers rows (heldout, heldout hard, swe) and the 2026-12-18 keel hard rows.

- 155 rows; 110 had at least one denial; 142 denials in all: Bash 88, Read 23, Monitor 19, Write 9, Edit 3.
- `denied_again`: 0 in every row. No denied call was ever tried again with the same input.

A refusal already stops the call, and none repeated, so a denial gate has nothing to save: NO_STRAND. The recording
stays (it costs nothing); reopen only if `denied_again` turns up above 0.
