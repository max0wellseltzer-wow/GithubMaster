type: experiment (25 new stacks, round 1 + confirm rounds 2-3)
status: measured 2026-11-25 (cloud session 9386e4a7, sonnet, wide task). Winner: x-apex.

# The x- stacks: more harness stacked on race-short

## Question

Max, 2026-11-25: "githubmaster is still using to many tokens even at its best settings so we need to stack more
harnesses and /skills to really cut down. ... run dozens of crazy experiments. Some using cross pollination and
some not." Does any new stack beat lean-long and race-short on the wide task, with every run RIGHT?

## How

- Task: `read-task/wide-exam.toml` (4 changes in 4 tools, graded by hidden tests after the session ends).
- `benchGHM.py --exam . --questions read-task/wide-exam.toml --model sonnet --arm <preset>`; one row per run in `workshop/bench/usage.txt`.
- 25 arms in round 1 (one run each). The leaders, plus two new stacks (x-apex, x-apex-tools), ran again in rounds 2 and 3.
- Ranked by `python -B workshop/bench/armsGHM.py wide-exam` (reads only, no tokens). An arm with any WRONG run loses, however cheap.

## Result (sonnet, wide task, list-price $)

| arm | runs | right | mean $ | min-max $ | turns | vs bare |
| --- | --- | --- | --- | --- | --- | --- |
| x-apex | 4 | 4/4 | 0.167 | 0.142-0.217 | 19 | -65% |
| x-apex-tools | 2 | 2/2 | 0.193 | 0.167-0.219 | 28 | -60% |
| x-cross-brace-sutra | 3 | 3/3 | 0.199 | 0.156-0.229 | 16 | -58% |
| x-grep | 3 | 3/3 | 0.207 | 0.189-0.225 | 27 | -57% |
| x-sutra | 3 | 3/3 | 0.210 | 0.195-0.227 | 17 | -56% |
| x-cross-kitchen | 1 | 1/1 | 0.211 | 0.211-0.211 | 30 | -56% |
| x-cross-batch-effort | 2 | 2/2 | 0.212 | 0.209-0.214 | 28 | -56% |
| x-batch | 1 | 1/1 | 0.239 | 0.239-0.239 | 31 | -50% |
| x-tight | 1 | 1/1 | 0.241 | 0.241-0.241 | 19 | -50% |
| x-no-agents | 1 | 1/1 | 0.241 | 0.241-0.241 | 19 | -49% |
| x-effort-low | 1 | 1/1 | 0.260 | 0.260-0.260 | 19 | -46% |
| x-no-mds | 1 | 1/1 | 0.271 | 0.271-0.271 | 21 | -43% |
| x-cross-heir-brace | 1 | 1/1 | 0.272 | 0.272-0.272 | 19 | -43% |
| race-short | 6 | 6/6 | 0.273 | 0.235-0.326 | 22 | -43% |
| x-tool-diet | 1 | 1/1 | 0.286 | 0.286-0.286 | 22 | -40% |
| x-brace | 1 | 1/1 | 0.289 | 0.289-0.289 | 26 | -39% |
| x-cross-nortk-tight | 1 | 1/1 | 0.292 | 0.292-0.292 | 27 | -39% |
| x-outcap | 1 | 1/1 | 0.315 | 0.315-0.315 | 25 | -34% |
| lean-long~graphify.base | 1 | 1/1 | 0.337 | 0.337-0.337 | 23 | -29% |
| x-cross-grep-tight | 1 | 1/1 | 0.340 | 0.340-0.340 | 47 | -29% |
| race-short~cache.keep | 1 | 1/1 | 0.390 | 0.390-0.390 | 33 | -18% |
| x-cross-ultra-min | 1 | 1/1 | 0.435 | 0.435-0.435 | 40 | -9% |
| lean-long~rtk.base | 1 | 1/1 | 0.464 | 0.464-0.464 | 29 | -3% |
| x-cross-small-batch | 1 | 1/1 | 0.594 | 0.594-0.594 | 43 | +25% |
| race-short~rtk.base~graphify.base LOSES (a WRONG run) | 1 | 0/1 | 0.188 | 0.188-0.188 | 16 | -61% |
| x-cross-diet-brace-sutra LOSES (a WRONG run) | 3 | 2/3 | 0.188 | 0.171-0.216 | 16 | -61% |
| lean-long LOSES (a WRONG run) | 9 | 6/9 | 0.327 | 0.275-0.398 | 20 | -31% |
| bare LOSES (a WRONG run) | 10 | 7/10 | 0.477 | 0.417-0.571 | 22 | +0% |
| x-cross-small-effort LOSES (a WRONG run) | 1 | 0/1 | 0.584 | 0.584-0.584 | 42 | +23% |

## What it means

1. **x-apex wins: 4/4 RIGHT, mean $0.167, -65% vs bare, about -40% vs race-short ($0.273, 6 runs).** It is race-short
   minus rtk, plus effort low, no Explore/Plan agents, the subagent model forced to haiku, 14 unused tools denied (Skill, Monitor, Agent, Task*,
   NotebookEdit, WebSearch, WebFetch, plan mode, AskUserQuestion), and a 4-turn written workflow: all Greps in one message, all ranged Reads in the next, edits, tests once; terse; end with one line.
2. **The workflow text does most of the work.** x-sutra (terse only), x-grep (grep then ranged reads) and
   x-cross-brace-sutra each cut 55-58% alone. Stacking them in x-apex adds about 7 points more.
3. **The tool deny is worth about $0.03 a run, not more, and it is not proven safe.** x-apex (with the deny, 4/4 RIGHT,
   $0.167) against x-apex-tools (all tools kept, 2/2 RIGHT, $0.193). But x-cross-diet-brace-sutra (x-cross-brace-sutra
   plus the same deny, $0.188) got one of 3 runs WRONG, and x-tool-diet alone ($0.286) saved less than any workflow arm.
   The words save most; the deny is a small extra to keep watching.
4. **rtk costs money on this task again.** Every arm that drops rtk.base is cheaper (also 17-the-contest.md: race-rtk +59%).
5. **cache.keep earns its place.** race-short~cache.keep cost $0.390 against race-short's $0.273.
6. **Cut too far and it backfires.** x-cross-ultra-min ($0.435, 40 turns) and x-cross-small-effort (WRONG, $0.584)
   cost more than the presets they started from: too little guidance means more turns.
7. **The lean-long and bare WRONG rows are one bad batch.** All 6 are from 2026-11-24 21:58-22:19, when bare failed too:
   the repo was broken then, not the presets. Every other lean-long run is RIGHT.

## Caveats

- One task, one model. Most arms have 1 run; only x-apex (4), x-cross-brace-sutra, x-grep and x-sutra (3 each) have repeats.
- `--paired` gives TIE for all of them: with one question, a WIN needs 6 questions that split. The saving is in cost, not grade.
- The bench runs with slash commands off, so the skill-listing cost (about 24.7 KB at start in the cloud) does not show here.

## Round 4 (2026-11-27): x-apex on the long task and on haiku

| task, model | arm | runs RIGHT | mean $ a run |
|---|---|---|---|
| long task (`long-cloud-exam.toml`), sonnet | x-apex | 2/3 | 0.40 |
| long task, sonnet | lean-long (earlier rounds) | 3/4 | 0.73 |
| long task, sonnet | bare (earlier rounds) | all RIGHT | 0.95 |
| wide task, haiku | x-apex | 3/4 | 0.034 |
| wide task, haiku | lean-long | 1/3 | 0.075 |
| wide task, haiku | bare | 1/2 | 0.080 |

- x-apex is the cheapest arm on both: about -45% vs lean-long on the long task, about -55% vs lean-long on haiku.
- x-apex is not proven safe: 1 WRONG run on each. The long-task miss passed 9 of 10 checks.
- Haiku gets the wide task WRONG often on every arm (bare 1/2, lean-long 1/3), so haiku's misses are not x-apex's alone.
- The haiku chain and the long-task chain ran at the same time on one machine. One haiku WRONG run reported unrelated changed files in its working tree; the two chains may have touched each other. Re-run alone before trusting the haiku WRONG rows.

## Next

- Re-run x-apex on haiku and on the long task, one chain at a time, to check the WRONG runs.
- Leave-one-out rent on x-apex (`--arm x-apex~<piece>`, then `benchGHM.py --rent`).
