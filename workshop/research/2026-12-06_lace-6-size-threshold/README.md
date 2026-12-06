# lace-6: at what project size does "send the whole project" stop beating a lean session?

Run 2026-12-06, haiku, 352 runs, 0 failed runs. Files: `pad.py` (makes the fixtures), `table.py` (the tables below),
`price_step.py` (the price probe), `rows-small.jsonl`, `rows-big.jsonl`, `rows-agentic.jsonl`.

## Question
lace-4 found that the `wide` arm, which puts every source file in one prompt and asks for the fixed files back, was
cheap and right on four small bug-fix fixtures (5 to 8 KB). How big can a project get before a lean session
(Read, Edit, Write, Bash, Grep and Glob; no MCP, slash commands or settings) is the better buy?

## Method
- `pad.py` grows each of the 4 lace-4 fixtures to 20, 30, 40, 60, 90, 120, 240 and 480 KB with a subpackage nothing
  imports, so the bug and its tests stay the same. There are two styles.
  - `pad`: helper modules about fees, rates and totals, so searches still hit noise.
  - `lure`: first 3 stale "legacy" copies of every file the fix changes, each still holding the bug, then the same
    helper modules.
  64 fixtures in all, seeded, generated outside the repo and linked in (`fixtures/` is ignored).
- Arms are lace-3's `drive.py`.
  - `wide`: up to 2 calls with the whole project, `--wide-max` raised to 10 MB.
  - `lean`: an agentic session with the lean switches.
  - `agentic`: a normal session, run only as an anchor on the pad 30 KB and 120 KB fixtures.
- Runs per cell:
  - 20 to 90 KB: 3 reps each for wide and lean.
  - 120 to 480 KB: 3 reps for lean and 1 rep for wide, because a wide run there costs $0.11 to $0.44.
  - The anchor arm: 2 reps.
- Right means the tests pass and the tests are untouched. Cost is the CLI's `total_cost_usd` summed over calls.

## Result: lean was the better buy at every size tested

| style | KB | arm | runs | right | mean $ | $ per right | median bytes sent | median s |
|---|---|---|---|---|---|---|---|---|
| pad | 20 | lean | 12 | 12/12 | 0.0027 | 0.0027 | 0 | 11.6 |
| pad | 20 | wide | 12 | 11/12 | 0.0027 | 0.0030 | 22,086 | 6.9 |
| pad | 30 | agentic | 8 | 8/8 | 0.0046 | 0.0046 | 0 | 10.4 |
| pad | 30 | lean | 12 | 12/12 | 0.0026 | 0.0026 | 0 | 10.1 |
| pad | 30 | wide | 12 | 11/12 | 0.0034 | 0.0037 | 31,032 | 7.6 |
| pad | 40 | lean | 12 | 12/12 | 0.0027 | 0.0027 | 0 | 11.7 |
| pad | 40 | wide | 12 | 10/12 | 0.0041 | 0.0049 | 42,518 | 8.4 |
| pad | 60 | lean | 12 | 12/12 | 0.0026 | 0.0026 | 0 | 10.0 |
| pad | 60 | wide | 12 | 12/12 | 0.0052 | 0.0052 | 62,632 | 8.1 |
| pad | 90 | lean | 12 | 12/12 | 0.0026 | 0.0026 | 0 | 9.8 |
| pad | 90 | wide | 12 | 11/12 | 0.0083 | 0.0090 | 93,439 | 10.2 |
| pad | 120 | agentic | 8 | 8/8 | 0.0047 | 0.0047 | 0 | 10.4 |
| pad | 120 | lean | 12 | 12/12 | 0.0029 | 0.0029 | 0 | 10.9 |
| pad | 120 | wide | 4 | 4/4 | 0.0145 | 0.0145 | 123,632 | 9.1 |
| pad | 240 | lean | 12 | 12/12 | 0.0032 | 0.0032 | 0 | 12.0 |
| pad | 240 | wide | 4 | 4/4 | 0.1413 | 0.1413 | 246,861 | 10.1 |
| pad | 480 | lean | 12 | 11/12 | 0.0033 | 0.0036 | 0 | 12.4 |
| pad | 480 | wide | 4 | 2/4 | 0.2764 | 0.5528 | 492,248 | 9.8 |
| lure | 20 | lean | 12 | 12/12 | 0.0026 | 0.0026 | 0 | 11.2 |
| lure | 20 | wide | 12 | 9/12 | 0.0025 | 0.0033 | 21,438 | 8.5 |
| lure | 30 | lean | 12 | 12/12 | 0.0027 | 0.0027 | 0 | 10.8 |
| lure | 30 | wide | 12 | 8/12 | 0.0039 | 0.0058 | 31,344 | 8.9 |
| lure | 40 | lean | 12 | 12/12 | 0.0027 | 0.0027 | 0 | 10.9 |
| lure | 40 | wide | 12 | 8/12 | 0.0038 | 0.0057 | 42,164 | 9.8 |
| lure | 60 | lean | 12 | 12/12 | 0.0029 | 0.0029 | 0 | 12.6 |
| lure | 60 | wide | 12 | 8/12 | 0.0055 | 0.0083 | 62,855 | 9.3 |
| lure | 90 | lean | 12 | 11/12 | 0.0029 | 0.0032 | 0 | 11.6 |
| lure | 90 | wide | 12 | 8/12 | 0.0083 | 0.0125 | 93,032 | 10.1 |
| lure | 120 | lean | 12 | 12/12 | 0.0028 | 0.0028 | 0 | 11.1 |
| lure | 120 | wide | 4 | 2/4 | 0.0177 | 0.0354 | 124,836 | 9.3 |
| lure | 240 | lean | 12 | 12/12 | 0.0033 | 0.0033 | 0 | 12.0 |
| lure | 240 | wide | 4 | 3/4 | 0.1426 | 0.1902 | 247,814 | 10.0 |
| lure | 480 | lean | 12 | 12/12 | 0.0032 | 0.0032 | 0 | 12.9 |
| lure | 480 | wide | 4 | 3/4 | 0.2766 | 0.3687 | 493,018 | 10.6 |

Totals:

| arm | runs | right | mean $ range across sizes |
|---|---|---|---|
| lean | 192 | 189/192 | $0.0026 to $0.0033 |
| wide | 168 | 114/168 | $0.0025 to $0.2766 |
| agentic | 16 | 16/16 | $0.0046 to $0.0047 |

Wide pad: 65/84. Wide lure: 49/84.

By fixture, summed over sizes:

| fixture | pad: lean / wide | lure: lean / wide |
|---|---|---|
| fx-datafile | 23/24 / 13/18 | 23/24 / **1/18** |
| fx-deep | 24/24 / 18/18 | 24/24 / 18/18 |
| fx-registry | 24/24 / 18/18 | 24/24 / 18/18 |
| fx-twostage | 24/24 / 16/18 | 24/24 / 12/18 |

## What this says
1. **There is no size in 20 to 480 KB where wide beats lean on cost per right fix.**
   - At 20 KB their mean costs tie ($0.0025 to $0.0027), and wide's misses put its cost per right above lean's.
   - From 30 KB on, wide costs more per run as well.
   - The crossover, if there is one, is below 20 KB, which is the size lace-4 tested (5 to 8 KB).
2. **A lean session's cost hardly depends on project size.** It rose 27%, from $0.0026 to $0.0033, while the project
   grew 24 times. It finds the bug with tests, search and a few reads, so the padding is never sent.
3. **Wide's cost tracks bytes sent, with a step between 120 KB and 240 KB.**
   - One call of about 55k tokens was priced at $0.011, and one of about 108k tokens at $0.108. That is 5 times more
     per token. The probe was `price_step.py`, on fx-deep pad. In both calls the input was written to the 1-hour
     cache.
   - The cause is not established here. The figure is the CLI's own `total_cost_usd`, and this study did not check
     it against an invoice or the price list.
   - Either way, a wide run at 240 KB and up cost 43 to 84 times a lean run.
4. **Wide fails on stale near-copies, not on size alone.**
   - On fx-datafile with lures, wide was right 1 time in 18. In every miss the project was left unchanged: no file
     the harness tracks differed. Its reply was not inspected, so why nothing applied is not known.
   - Pad (no lures) fx-datafile: 13/18. fx-twostage with lures: 12/18. lean: 23/24 and 24/24 on the same fixtures.
5. **Wide's one win is wall time, and only on small projects.** Its median run was 2.7 to 4.7 s shorter at 20 KB.
   The gap shrank as the projects grew, and at pad 90 KB wide was 0.4 s slower.
6. **The normal session (agentic) was always right but cost 1.6 to 1.8 times lean**, the same ratio as lace-4.

## Limits
- One model (haiku). lace-4's sonnet runs were skipped on purpose.
- Synthetic padding and lures. A real project's noise differs, but lures are what real repos are full of: old copies,
  vendored files, backups.
- Wide at 120 KB and up has 1 rep per fixture (n = 4 per cell), so its right counts there are rough. Its costs are not:
  they vary little between fixtures.
- Lean "sent 0 bytes" only means the harness sent no source in the prompt. The session read files itself, and that is
  in its cost.

## Consequence for the fix-tests command
Default to a lean session. Whole-project sending saves wall time only and loses accuracy whenever near-duplicates
exist. Consider it only for projects under about 20 KB with no copies of the files under fix, and then only when speed
matters more than one miss in four.
