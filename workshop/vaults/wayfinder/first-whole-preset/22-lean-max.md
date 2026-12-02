type: experiment (49 arms on lean-max, 4 screen rounds + a 5 v 5 confirm)
status: measured 2026-11-27 (cloud session 012R3CnZ, haiku, long-cloud exam). Winner: x+winners, saved as preset `lean-winners`.

# lean-max: dozens of stacks on the long task

## Goal anchor

Max: "cut our token-context-byte-usage usage down by 68% or more". Baseline: today's lean-long. Metric: billed $ (pass 1), then raw tokens in + out (pass 2). Cap $18.

## How

- Arms: `22-loadout/sit_stacks.py` (49 arms = lean-max + pieces / env / steps, minus pieces). Score: `22-loadout/score_runs.py long-cloud --since 2026-11-25T06:00`.
- Exam: `workshop/vaults/wayfinder/first-whole-preset/long-task/long-cloud-exam.toml` (then in workshop/bench/long-task/), 10 phases, 10 checks, haiku.
- Screen: 1 run per arm. Confirm: 5 runs per top arm, medians.

## Result: 5 v 5 (haiku, medians of 5 runs)

| Arm | $ | vs lean-long | Raw tokens | vs lean-long | 10/10 runs |
|---|---|---|---|---|---|
| x-lean-long (baseline) | 0.114 | 0% | 3.72M | 0% | 5/5 |
| **x+winners** | **0.071** | **-38%** | 2.56M | -31% | 4/5 |
| x+recipes-cold | 0.075 | -34% | 2.70M | -27% | 4/5 |
| x+ultimate | 0.076 | -33% | 2.83M | -24% | 3/5 |
| x+sink-cold | 0.078 | -32% | 2.59M | -30% | 4/5 |
| x+effort-low | 0.079 | -31% | **2.30M** | **-38%** | 4/5 |

x+winners = lean-max + memory.recipes, budget.fresh, reads.outline, packet.delta, trim.quiet + effort low + thinking off. Saved: `loadout/presets/experiments/lean-max/lean-winners.json` (then loadout/presets/lean-winners.json).

## Five bins

1. Works, keep: x+winners (best $), x+effort-low (best raw). rtk earns its keep (x-no-rtk $0.12).
2. Works a little: memory.recipes, sink-cold, recipes-cold, budget.fresh, reads.outline. Dropping graphify or fractal costs nothing on this exam ($0.09 each, 10/10).
3. No gain: terse, batch, noread, nothink steps ($0.10-0.11); mega, sink ($0.11).
4. Costs more: forced skills: sutra $0.11, braid $0.11 (9/10), indra $0.12, ops-lean $0.11, longrun $0.14, receipt-cage $0.18. small-out +9% raw.
5. Splits the metrics: early compaction. x+pct30 -35% raw but +72% $; x+recipes-raw -30% raw but +70% $. Each compaction rewrites the cache at 2x.

## Pass 2 (raw tokens)

Best raw arm is x+effort-low (-38%). Early compaction wins raw but loses $, so for $ do not lower CLAUDE_AUTOCOMPACT_PCT_OVERRIDE. CLAUDE_CODE_AUTO_COMPACT_WINDOW below 100000 does nothing (Claude Code floors it).

## Caveats

- Not at -68%. Best is -38% $. The task's own work (reading and editing in 10 phases) is most of what is left.
- Quality: every lean arm missed one check in 1 of 5 runs; lean-long did not. Effort low + thinking off are in all of them: the likely cause, not proven.
- One run is ±30% noise. Screen numbers are leads only; the table above is the 5-run confirm.

## Incidents and fixes

- From a worktree, every run read 9/10: the exam copy had nothing tracked, so git selftests failed. Fixed in benchGHM (master made the same fix; merge took master's).
- budget.fresh and packet.receipts selftests touched the real repo under a hook's CLAUDE_PROJECT_DIR. Fixed: they pop it first.
- 2026-11-25 screen ran Max's 7-day plan to 100%: 42 runs came back api_error, and the first "-50 to -70%" claim came from them and was false. Fixed: `plan_used()` stops new arms past 50%; score_runs leaves out broken runs.

## SPOF

The meter: all numbers come from usage.txt rows via score_runs. If the meter miscounts, every row is off together.

## Next decider

Does lean-winners keep 10/10 with effort medium (thinking off)? If yes at under $0.08, that becomes the preset. Then: on sonnet, does the -38% hold?
