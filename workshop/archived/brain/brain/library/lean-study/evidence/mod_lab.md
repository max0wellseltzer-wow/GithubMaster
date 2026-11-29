# Session start size: lab copy of max-buttons (2026-10-31)

Lab copy: `scratchpad\mod_lab` (live mod untouched). Measure = input + cache_creation + cache_read from `usage`, one trivial headless run from C:\Autotrade, sonnet, claude 2.1.316.
Raw runs: `scratchpad\runs\*.json`, `runs\results.jsonl`. Dumps (full texts): `mod_lab\dump\` (compose.json, context.json, tool_*.json, attach_*.json).

## Method notes
- settings.json sets env CLAUDE_CODE_PLUGIN_DIRS to the live mod and overrides the shell variable (first lab run did not load the lab). Runs use `--settings '{"env":{"CLAUDE_CODE_PLUGIN_DIRS":"<lab>"}}'` instead.
- Baseline: first run read 15,435 (another worker was editing); three later runs, live mod and lab dump-only, all read **15,858**. 15,858 is the baseline.
- Steps 1-2 ran with a dump-only entry (`hooks\lab.ts`, config-driven) so none of Max's buttons wrote data. Step 3 runs the full mod (register.tsx) with its data paths redirected to `mod_lab\data`.
- Two modules in hooks.json loaded nothing (one run); use one entry module.

## Step 1: dump (chars; start = lean + print + skills traits)
| Part | Size |
|---|---|
| System prompt | lean_body 2025 (shared); pronouns 357; action_caution 520; session_guidance 662; env_info_simple 579; context_management 280; act_dont_rederive 277 (all session) |
| Context blocks | claudeMd 10444; userEmail 272; currentDate 27 |
| Tools in list (description chars) | Agent 3227, Bash 1559, Skill 1417, ToolSearch 953, Read 790, ListAgents 777, Grep 477, WebSearch/WebFetch 334/469 (deferred), Edit 360, Write 240, Glob 140 |
| Already deferred | Monitor 6581, SendMessage 4259, SendToProject 1921, SendToProjectContext 577, WebFetch, WebSearch, TaskStop 364 |
| Attachments (chars) | instructions 10444 (same text as claudeMd), agent_listing_delta 2532, skill_listing 969, environment 830, hook_success 339+552 (Max's SessionStart hooks), session_context 530 (same text as userEmail), deferred_tools_delta 331, model 128, date 27, nested_memory 1703 (appears when a Read opens a folder with its own CLAUDE.md) |

Note: the tool schemas weigh far more than the description text (Grep: 477 chars of description, 1,276 tokens when deferred).

## Step 2: one change at a time (tokens vs 15,858)
| Change | Start | Saved |
|---|---|---|
| a. defer Agent | 14,120 | 1,738 |
| a. defer Skill | 15,235 | 623 |
| a. defer Grep | 14,582 | 1,276 |
| a. defer Glob | 15,581 | 277 |
| a. defer Write | 15,622 | 236 |
| a. defer Edit | 15,510 | 348 |
| a. defer all six | 11,360 | 4,498 |
| a. defer ListAgents (extra; only useful beside SendMessage, itself deferred) | 14,396 vs 14,801 | 405 |
| b. shorter Agent text (3227 to ~2600 chars) | 15,663 | 195 |
| b. Bash | 15,785 | 73 |
| b. Grep | 15,809 | 49 |
| b. Read | 15,775 | 83 |
| b. Skill | 15,773 | 85 |
| b. Edit | 15,828 | 30 |
| b. all six together | 15,343 | 515 |
| c. drop pronouns | 15,745 | 113 |
| c. session_guidance dropped / shortened | 15,624 / 15,757 | 234 / 101 |
| c. env_info_simple dropped / shortened | 15,602 / 15,701 | 256 / 157 |
| c. context_management dropped / shortened | 15,781 / 15,822 | 77 / 36 |
| c. act_dont_rederive dropped (kept: it shortens replies) | 15,777 | 81 |
| c. combo (drop pronouns+env, shorten guidance+context) | 15,352 | 506 |
| d. silence agent_listing_delta | 14,944 | 914 |
| d. silence instructions (= claudeMd block, Max's CLAUDE.md files) | 11,810 | 4,048 |
| d. silence hook_success | 15,454 | 404 |
| d. silence skill_listing | 15,495 | 363 |
| d. silence environment | 15,573 | 285 |
| d. silence session_context (= userEmail block) | 15,684 | 174 |
| d. silence deferred_tools_delta | 15,730 | 128 |
| d. silence model | 15,802 | 56 |
| d. silence date | 15,844 | 14 |
| d. silence total_tokens_reminder | 15,858 | 0 (never fired) |
| d. silence everything ("*") | 9,470 | 6,388 |
| context block currentDate dropped | 15,858 | 0 (engine sends its own) |

### 2a: does ToolSearch really load deferred tools? (all six deferred; prompt names the tool)
| Prompt | Control (no defer) | Deferred |
|---|---|---|
| Grep a count | 2 turns, 31,954 summed ctx, $0.030 | 3 turns (ToolSearch first), 37,541, $0.058 |
| Write a file | 2 turns, 32,132, $0.031 | 2 turns, 23,247, $0.031: model called Write directly, worked |
| Agent spawn | 2 turns, 32,174 | called Agent directly, worked (stream-json checked) |
Grep needed the ToolSearch round trip; Write and Agent were accepted without it. Behaviour varies by run, so budget one extra turn per first use. Costs here include cache-write noise ($ not a clean comparison); each deferred turn is 4,498 tokens smaller on cache read.

### 2b: rewrites were accepted by the API/engine (no refusal on description). Only `provider` is pinned. The texts keep every fact and safety line; they are in `mod_lab\trim\desc\`.
### 2c: kept, not touched: lean_body (security-testing refusal, permission-denied rule, hook feedback, pasted-content injection rule, tool preference, parallel calls), action_caution (confirm before hard-to-reverse actions, faithful reporting), act_dont_rederive. Droppable with little loss: pronouns, env_info_simple (kept short in the build), parts of session_guidance, context_management.
### 2d: total_tokens_reminder: not seen in 1-3 turn runs (not in the type list); silencing it by name is accepted and changes nothing here. Safe to silence by evidence: none of the others without losing a fact. Trimmed instead (not silenced): agent_listing_delta.

## Step 3: best combination (production form, `hooks\trim.ts`, called from register.tsx)
Contents: shorter descriptions (Agent, Bash, Grep, Read, Skill, Edit), shortened sections (session_guidance, env_info_simple, context_management) plus pronouns left out, shortened Explore/general-purpose/Plan lines in agent listing (tool lists untouched), deferral of Agent, Skill, Grep, Glob, Write, Edit, ListAgents. Every rewrite applies only if the engine text still starts with its anchor and the new text is shorter; every hook returns the engine's result on any error; `trim\config.json` (`{"defer":[...]}`) overrides the deferral list.

| Build | Start | Saved | vs baseline |
|---|---|---|---|
| Baseline | 15,858 | 0 | |
| No deferral (texts only) | 14,801 | 1,057 | -6.7% |
| plus ListAgents | 14,396 | 1,462 | -9.2% |
| plus Agent, Skill, ListAgents | 12,315 | 3,543 | -22.3% |
| **Default: all seven deferred** | **10,257** | **5,601** | **-35.3%** |
| Fallback test: trim folder missing (engine texts, deferral + listing trim stay) | 10,707 | | works, no crash |

Not done: claudeMd (4,048 tokens, Max's own CLAUDE.md files; shortening them is Max's call), hook_success (Max's hooks).
Recommendation: if the extra ToolSearch turn on Grep/Edit/Glob/Write annoys, set `{"defer":["Agent","Skill","ListAgents"]}` (12,315).
