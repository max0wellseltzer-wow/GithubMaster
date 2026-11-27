# Findings, 2026-11-25 to 11-27

848 headless sessions (a few ERROR rows retried). 55 arms run: 20 single cuts, 18 CLI crosses, 17 settings forms, crosses and presets on top of
lean-long. Haiku on 5 recall questions (3 runs each); Sonnet on one real edit (rent-csv,
graded by a hidden test, 2 runs each). Every number: `RESULTS.md`, `results.jsonl`.

## What was built from it

| Built | Where | What it does |
|---|---|---|
| `tools.core` | `loadout/kits/tools/tools.core/` | built in parallel by another session (`2026-11-25_harness-stacking`, merged first) and kept; this work only adds `--no-agents` (denies Agent/Task). Tested here as `coredeny`, its own deny list |
| `skills.skeleton` | `loadout/kits/skills/skills.skeleton/` | output style `Skeleton`: `keep-coding-instructions: false` plus five short rules |
| `lean-skeleton` | `loadout/presets/use/lean-skeleton.json` | lean-long (now holding tools.core) + skills.skeleton. Subagents kept |
| `lean-bone` | `loadout/presets/use/lean-bone.json` | lean-long with tools.core --no-agents + skills.skeleton, no subagents.base |

Apply: `python loadout/presets/presetGHM.py apply lean-skeleton <repo>` (or `lean-bone`).

## The numbers that decided it

Against lean-long as it was before tools.core joined it (the presets were measured then; master's lean-long now already holds the core-tool cut, so against it the Skeleton style alone measured -32% on haiku recall). List cost (`total_cost_usd`). All rows all right unless said.

| Arm | Haiku recall (15 runs) | Sonnet edit (2 runs) |
|---|---|---|
| lean-long | $0.00293 (0%) | $0.225 (0%) |
| + Skeleton style | -22% | -33% |
| + core tools + Skeleton | -44% | -39% |
| + core tools, no subagents, Skeleton | -55% | -44% |
| **lean-skeleton, applied whole** | **-52%** | -26% |
| **lean-bone, applied whole** | **-51%** | -41% |
| CLI skeleton (`--system-prompt` replaced, 4 tools, terse) | -54% | **+68%** |

## Lessons

1. **Two levers carry it: fewer tool definitions (the prefix) and fewer turns.** Core-tool denies cut the first
   request from 19,806 to 11,937 tokens (8,970 without Task). The Skeleton style cuts turns (3.6 -> 2.5).
2. **A cut that wins on short questions can lose on real work.** Replacing the whole system prompt was the cheapest
   recall arm and cost 68% more on the edit: the session flailed (900+ s, many more turns). Keep Claude Code's
   own system prompt; swap only its coding section (an output style does exactly that).
3. **Neutral on top of lean-long (within noise, 15 runs each):** low effort / thinking off (-1%), skill listing
   squeezed (-4%), hooks off (-5%), graphify MCP off (+3%), app-tool denies alone (+3%, but 2,255 fewer prefix
   tokens), a symbol index file (+6%). Pasting the whole symbol index into the prompt: +3% (its 27k tokens ride
   every turn).
4. **Stacked, the neutral ones still help a little:** core denies alone -18%; with the style -44%. The style
   makes the smaller prefix pay, because fewer turns each re-read it.
5. **Single cuts on the repo as committed (no preset), haiku:** only 4 tools -46%, Bash only -48%, `--safe-mode`
   -29%, stop-early instruction -22%, one-chained-command instruction -19%, effort low -18%.

## Traps found on the way

- `--strict-mcp-config` with the repo's hooks on: the Stop hook keeps a finished session going until it is killed
  (900 s per run, wave 1). The driver now closes stdin and caps a recall run at 300 s.
- `--bare` cannot log in on this cloud account (OAuth, no API key): every run failed. Not usable here.
- `presetGHM.py apply` refuses a folder that is not a git repository: the copy is `git init`-ed first.

## Not settled

- Sonnet edit numbers rest on 2 runs per arm: a lead, not a result. Re-run with `--reps 4` before trusting
  -39% vs -44%.
- lean-bone denies Skill and Task. Long sessions that need a subagent for wide reading, or a skill Claude should
  start by itself, should use lean-skeleton.
- Not measured: long sessions with compaction (`long-task/`), resumes, Opus.
