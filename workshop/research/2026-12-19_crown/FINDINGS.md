# Crown: one bar for "the best default", GHM's exams and industry benchmarks together (2026-12-19)

Max, 2026-12-19: "build something so objectively awesome, combinations and testing/vetting wise, that you can
objectively call it the best ... wins on the industry gold standard AI benchmarks as well", then "search for any new
benchmarking updates on the web" and "implement all useful or relevant finds".

## What was built

| Piece | Where | Proof |
|---|---|---|
| contenders `crown` (keel + rtk.base + caveman.core tight) and `crown-map` (+ graphify, fractal) | `loadout/presets/experiments/crown/` | both `presetGHM.py apply ... --local` clean |
| the judge: every panel at once, pre-registered bar, bootstrap bounds, Bonferroni over rivals | `workshop/bench/crownGHM.py` | `--selftest` ok; `verdict spark-long` runs on the live rows |
| Terminal-Bench 2.0 arms through Harbor, the official harness: a GHM preset installed in each task container | `tbench_arms.py`, `tbench/ghm_agent.py` | `--selftest` ok; panel pre-registered (`tbench_plan.json`); preset bundle builds with host-only hooks removed |
| flow `crown-gauntlet` (pre-register, breed, loop{arm-tournament, industry-bench, crown-verdict}), used by `crown-default` | `loadout/skills/flow/flow-blocks/` | `flow.py check` ok on both |
| blocks `breed`, `crown-verdict`; `industry-bench` now covers Terminal-Bench too | same | same |
| agent `ghm-steward`: install, update, improve presets as domain combos | `.claude/agents/ghm-steward.md` | |
| tournament for the GHM panels | `workshop/bench/tournaments/open/2026-12-19_crown.txt` | `seriesGHM.py --tournament ... --status` |

## Web findings, and what was done with each

| Finding | Source | Done |
|---|---|---|
| SWE-bench Verified is saturated at the frontier (97% top score, 2026-09; Vals stopped running it on new models) | [Vals.ai](https://www.vals.ai/benchmarks/swe_bench_verified) | kept, on haiku only, where it still ranks (industry-bench block says so) |
| Terminal-Bench is the agent board in use now (2.0/2.1 on Harbor, 4.x cited in Dec 2026); it reports tokens and $ per run | [Snorkel TB 2.1](https://snorkel.ai/leaderboard/terminal-bench-2-1/), [morphllm, Dec 2026](https://www.morphllm.com/best-ai-coding-agents-2026), [Harbor docs](https://harborframework.com/docs/running-tbench) | IMPLEMENTED: `tbench_arms.py` on terminal-bench@2.0, the version Harbor's registry serves here |
| The scaffold moves a score by several points | [botmonster](https://botmonster.com/ai/beyond-swe-bench-ai-coding-benchmarks-complicated-story/) | the reason a preset can win an industry board at all: same model, the preset is the one change |
| Harbor runs Claude Code natively (`-a claude-code`), custom agents by import path, agent env with `--ae` | [Harbor agents](https://mintlify.com/harbor-framework/harbor/integrations/agents) | IMPLEMENTED: `GHMClaudeCode` subclasses Harbor's own agent |
| SWE-Bench Pro: 731 public tasks, but Epoch rates it "Flawed" (30%+ of tasks broken in audits) | [Scale](https://scale.com/leaderboard/swe_bench_pro_public), [Epoch](https://epoch.ai/benchmarks/swe-bench-pro/review) | NOT used: a broken task grades nothing; revisit if a cleaned "Pro Verified" set ships ([arXiv 2609.08149](https://arxiv.org/pdf/2609.08149)) |
| Agent memory benchmarks: MemoryArena (multi-session, 57 steps on average), AMA-Bench (lossy memory loses to long context) | [MemoryArena](https://arxiv.org/html/2602.16313), [AMA-Bench](https://arxiv.org/pdf/2601.20730) | the judge requires the memory panel (`ghm:memory`, GHM's held-out three-session exam) for every contender; MemoryArena as a panel is the next build (its tasks are not a coding repo: needs an adapter) |
| AMA-Bench: compressed memory can lose to plain long context | same | a direct test of keel and crown: bare on the memory panel is now REQUIRED, not optional |

## Blocked here (cloud container, 2026-12-19)

- Docker Hub answers 429 Too Many Requests to anonymous pulls from this container, so the task images of
  Terminal-Bench (and new SWE-bench images) do not pull. Fix: run on a PC, or `docker login`.
- The task containers cannot reach the API through this container's proxy; Harbor's Claude Code needs
  ANTHROPIC_API_KEY inside them. Fix: run on a PC with a key, or a Harbor cloud environment (Daytona).

## Where it stands

`crownGHM.py verdict spark-long`, on the rows on disk at this commit: NOT CROWNED, 12 panel x arm cells missing.
spark-long is the cheapest arm measured on headroom (0.29x bare, 26 runs, all right) and recall (0.56x), level on
SWE-bench Verified (5/10 both, 1.11x cost), one run behind bare on long-cloud (n=6). Nothing can be crowned before
the missing cells are bought: `crownGHM.py missing crown`.
