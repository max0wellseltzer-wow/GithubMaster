# HOLD checks: results (2026-11-02, session 2acf25f1; Max: "use what run did and found fully")

Every HOLD idea from Run 3's two decision files, less the ten already run as GT526-GT535 (`plans/PLAN.md` section 47): 226 ideas in 12 batches, Sonnet workers, read-only, brief in `BRIEF.md`. One row per idea in `out_00.jsonl` to `out_11.jsonl`; tally by `python -B tools/hold_summary.py`. Not a trading result. Worker results are spot-checked, not all re-derived: treat each row as a lead with its `how`.

| | Count |
|---|---|
| RAN | 170 |
| NOT_RUN (mostly outside data, or over the time limit) | 52 |
| NOT_FOUND | 4 |
| CONFIRMED | 109 |
| OPEN | 70 |
| ALREADY_CORRECTED | 14 |
| WRONG | 13 |
| UNSTABLE | 12 |
| NOTHING_THERE | 8 |

## In our own repo: what can be acted on
- `data/pools/fred/FAILURES.jsonl` (recounted): 109 lines, 103 HTTP 400 on ALFRED vintage pulls and 6 HTTP 404 on `series/WILL5000PR.csv`, from 10-26 to 10-27. They fail in all 3 runs told apart by hour stamp, and quietly. (P063)
- `brain/sleep.ps1` hasn't stamped since 10-27. No scheduler for it was seen in settings. (P060)
- A documented main-chat 5-minute cache switch exists (`FORCE_PROMPT_CACHING_5M`), per our own research notes. Section R of the savings doc says "no switch found", so the -21.8% estimate can now be tested in Run 2. (P081)
- `modgen` and `crucible` are imported only by tests; the wiremap labels modgen's edge WIRED. (P069)
- The ruflo hook runs an unpinned `npx ... ruflo@latest` and swallows failures; the plugin is off, so it isn't running. (P074)
- `resumed.txt` hides one note still marked OPEN, `handoffs/2026-11-01_1648_db02b806.md`. It may have been resumed in practice. (P064)
- `check_compounds.py` reports PROBLEMS FOUND because `THE_ONE_PLAN_2026-10-13.md` is missing, so "132 CLEAN" can't be reproduced. (P025)

## In the corpus: 13 WRONG
M147 (the "exact" clock-rate formula holds only with proper distance), M292 (no l=2 value is self-consistent), M322 (two of four claims wrong), M459 (zeros sit 0.019-0.028 from rho, not 0.005), M788 (DEC windows not reproduced), M807 (the "FAIL" is an unsimplified radical; the ratio is exactly -1), M1167 (residues are -1/2 and 1/6, not -3/2 and 13/6), M1187 (a constant profile costs 0, so the "minimum" is false), M1201 (stated coefficients miss -0.0224 by about 180 times), M1205 (the bound gives nothing, and 5/9 isn't derived), M1237 (S isn't a projector), and P049 and P098 (two premises about our own files: tests.json's duplicate lines are JSON structure, and Grok1 does hold 7 scripts).

## Corrections on the way
- M792 first came back WRONG. The worker had assumed the wrong sequence; sent back to read `r12.py`, it found the claim CONFIRMED. A worker's confident WRONG can be its own misreading.
- Batch 03 first skipped 15 of 20 rows and said so; it was sent back and finished them.
