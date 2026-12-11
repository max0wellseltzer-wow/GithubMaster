# lace-6: at what project size does "send the whole project" stop beating a lean session?

Run 2026-12-06, haiku, 352 runs, 0 failed runs. Files: `pad.py` (makes the fixtures), `table.py` (the tables below),
`price_step.py` and `price_step.out` (the price probe and its output), `rows-small.jsonl`, `rows-big.jsonl`, `rows-agentic.jsonl`.

## Question
lace-4 found that the `wide` arm, which puts every source file in one prompt and asks for the fixed files back, was
cheap and right on four small bug-fix fixtures (4 to 14 KB). How big can a project get before a lean session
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
  - `agentic`: a default session (all built-in tools except WebFetch, WebSearch, Agent and Task; settings, MCP and
    slash commands on), run only as an anchor on the pad 30 KB and 120 KB fixtures.
- Runs per cell:
  - 20 to 90 KB: 3 reps each for wide and lean.
  - 120 to 480 KB: 3 reps for lean and 1 rep for wide, because a wide run there costs $0.011 to $0.44 ($0.11 and up from 240 KB).
  - The anchor arm: 2 reps.
- Right means the tests pass and the tests are untouched. Cost is the CLI's `total_cost_usd` summed over calls.
- Bytes sent is the source payload of one wide call; a 2-call run sends it twice.
- **Cache across reps.** The wide prompt for a fixture is byte-identical in every rep, so reps 1 and 2 read the
  prompt cache that rep 0 wrote. The 20 to 90 KB wide means include those cheap reruns; the 1-rep 120 to 480 KB cells
  do not. The rep-0 table below is the fair price comparison. Lean barely changes between reps.

## Result: lean was the better buy at every size tested, once caching is taken out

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
| lean | 192 | 190/192 | $0.0026 to $0.0033 |
| wide | 144 | 114/144 | $0.0025 to $0.2766 |
| agentic | 16 | 16/16 | $0.0046 to $0.0047 |

Wide pad: 65/72. Wide lure: 49/72.

First runs only (rep 0, nothing cached for wide yet), pad and lure together, 8 runs per cell:

| KB | wide mean $ | wide right | lean mean $ | lean right |
|---|---|---|---|---|
| 20 | 0.0036 | 7/8 | 0.0026 | 8/8 |
| 30 | 0.0055 | 6/8 | 0.0026 | 8/8 |
| 40 | 0.0065 | 5/8 | 0.0026 | 8/8 |
| 60 | 0.0095 | 7/8 | 0.0026 | 8/8 |
| 90 | 0.0126 | 6/8 | 0.0027 | 8/8 |
| 120 | 0.0161 | 6/8 | 0.0029 | 8/8 |
| 240 | 0.1419 | 7/8 | 0.0031 | 8/8 |
| 480 | 0.2765 | 5/8 | 0.0033 | 8/8 |

By fixture, summed over sizes:

| fixture | pad: lean / wide | lure: lean / wide |
|---|---|---|
| fx-datafile | 23/24 / 13/18 | 23/24 / **1/18** |
| fx-deep | 24/24 / 18/18 | 24/24 / 18/18 |
| fx-registry | 24/24 / 18/18 | 24/24 / 18/18 |
| fx-twostage | 24/24 / 16/18 | 24/24 / 12/18 |

## What this says
1. **There is no size in 20 to 480 KB where wide beats lean on cost per right fix.**
   - On first runs wide cost more than lean at every size, 1.4 times at 20 KB and rising from there.
   - In the all-reps table the 20 KB means tie ($0.0025 to $0.0027), but only because wide's reruns read its own cache.
   - lace-4 found wide cheaper than lean on 3 of 4 fixtures at 4 to 14 KB (also all reps, so also cache-helped). The
     crossover, if there is one for a first run, is below 20 KB.
2. **A lean session's cost hardly depends on project size.**
   - From 20 KB to 480 KB its mean went from $0.0027 to $0.0033 (+23%; mean tokens 56k to 71k) while the project grew
     24 times. Every lean cell stayed between $0.0026 and $0.0033.
   - Probably it reaches the bug through the failing test and search without reading the padding. The transcripts
     were not checked for that.
3. **Wide's cost tracks bytes sent, with a 5 times step between 120 KB and 240 KB.**
   - One call of about 55k tokens was priced at $0.011, and one of about 108k tokens at $0.108 (`price_step.out`, on
     fx-deep pad). In both calls the input was written to the 1-hour cache.
   - The repo's own price list explains it. `loadout/kits/limit/budget/budget.bill/prices.json` gives
     claude-haiku-5-5 a tier above 100,000 prompt tokens: input $0.10 to $0.50 per million, 5 times. The 240 KB
     prompts are past that line; the 120 KB ones are not.
   - A wide run at 240 KB and up cost 43 to 85 times a lean run.
4. **Lures hurt wide on 2 of the 4 fixtures, and not at all on the other 2.**
   - fx-datafile: 13/18 with pad, 1/18 with lures. Every fx-datafile miss, with or without lures, left the project
     unchanged. The driver does not keep the reply, so whether the model answered wrongly or its answer did not
     parse is not known.
   - fx-twostage: 16/18 with pad, 12/18 with lures. These misses changed files but left the tests red.
   - fx-deep and fx-registry: 18/18 both ways. Lean: 23/24 or 24/24 everywhere.
5. **Wide's one win is wall time.** Its median run was shorter than lean's in 15 of 16 cells, by 1 to 4.7 s, at every
   size up to 480 KB. The one exception was pad 90 KB, where wide was 0.4 s slower. The gap did not shrink steadily
   with size.
6. **The normal session (agentic) was always right but cost 1.6 to 1.8 times lean**, the same ratio as lace-4.

## Limits
- One model (haiku). lace-4's sonnet runs were skipped on purpose.
- Synthetic padding and lures. A real project's noise differs. Old copies, vendored files and backups are probably
  common in real repos, but this was not measured.
- Wide at 120 KB and up has 1 rep per fixture (n = 4 per cell), so its right counts there are rough. Its cost per call
  varies little between fixtures, but a run that needs a second call (fx-twostage always, fx-datafile on a miss) costs
  about twice as much.
- Lean "sent 0 bytes" only means the harness sent no source in the prompt. The session read files itself, and that is
  in its cost.

## Consequence for the fix-tests command
Default to a lean session. Sending the whole project saves a few seconds a run and nothing else, and it costs more on
a first run at every size tested. Consider it only for projects of about 20 KB or less with no copies of the files under
fix (pad 20 KB: wide 11/12, lean 12/12), and only when speed matters more than about one miss in twelve.
