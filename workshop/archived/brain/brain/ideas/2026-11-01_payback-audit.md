# Payback audit, 2026-11-01 (read-only; nothing was changed, committed or deleted)

Max: "make sure we do not keep a single thing that can never ever manage to pay for itself."

## How cost is counted
- Window: the last 7 days of ~/.claude/projects transcripts (150 sessions, 868 prompts, 6,222 main replies, 4,328 subagent replies, 16,216 tool calls). Hook fires = tool calls matching its matcher; ms per fire = this PC's `python -S -B` floor of 187 ms plus the hook's own work, timed 5 runs each on 11-01 with a benchmark running (inflated; tv-guard's 583 ms has no -S).
- Dollars at tools/cost_truth.py list prices. Blended from the week: cache write $5.85/M (1 h $8 and 5 min $5 on Opus), cache read $0.20/M Opus, $0.10/M Sonnet. A token in the start context costs $14.15/M-token-week per main session (write + 41.5 replies of re-read), $5.5 per subagent start (173 spawns), $10.0 mid-session, $10.85 after a compact. One 1,000-token start item = $3.07/wk (main + subagents).
- Hook latency is NOT priced in dollars (cost_truth has no price for it); wall minutes are shown. Hooks that print nothing cost $0 in tokens.
- My own scan of the week's transcripts sums to $786 list ($236 output, $351 writes, $199 reads); the $1,500/wk you gave is the denominator below. The two disagree; I did not reconcile them.
- Benefit is only what the transcripts or logs show. 'Est.' marks a calculation, not a measurement. Counterfactual agent savings assume general-purpose would have done the same job.

## Table, sorted by cost per week

| # | Item | Fires/wk | ms/fire | Wall min/wk | Tokens injected | Cost $/wk | Benefit/wk (source) | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | CLAUDE.md pair (~/.claude + C:\Autotrade) instructions block | 150 | - | 0.0 | 4048 | 12.44 | Max's rules; 10,444 chars = 4,048 tokens (mod_lab silence test) | PROTECTED (Max's rules) |
| 2 | Tool schema: Bash (1,686 tok) | 4,924 | - | 0.0 | 1686 | 5.18 | 4,924 calls/wk | PAYS (4,924 calls/wk; cannot work without) |
| 3 | Tool schema: Read (1,091 tok) | 3,041 | - | 0.0 | 1091 | 3.35 | 3,041 calls/wk | PAYS (3,041 calls/wk) |
| 4 | Deferral of 7 tools via mod trim.ts (Agent 1,738, Grep 1,276, ListAgents 405, Skill 623, Edit 348, Glob 277, Write 236 = 5,601 tok) incl. ToolSearch turns | 106 | - | 0.0 | - | 3.18 | saves 5,601 tok x $3.07/1k = $17.2/wk; ToolSearch turns 106/wk x $0.03 = $3.2 (this row's cost) | PAYS (net +$14.0/wk) |
| 5 | brain/CLAUDE.md nested memory (loads when a Read opens brain/) | 168 | - | 0.0 | 810 | 1.36 | 3,237 chars x 168 loads/wk; a map that 'holds nothing' | UNKNOWN (archive it 1 week; count Grep/Glob calls inside brain/ per session) |
| 6 | Harness blocks: environment 285 + deferred_tools_delta 128 + model 56 + date 14 = 483 tok | 150 | - | 0.0 | 483 | 1.03 | cwd/platform/model used every session | PAYS (needed every session; cost $1.0/wk) |
| 7 | Recurring notes: brain/ideas (49 files since 10-31, ~200 KB text) | 49 | - | 0.0 | - | 1.00 | not auto-loaded; output ~50k tok x $20/M = $1.0 for 10-31..11-01 (one-off burst, not weekly); read-back not measured | UNKNOWN (count Reads of brain/ideas/*.md by later sessions) |
| 8 | Custom skill: handoff (127 tok listing + 8 uses) | 8 | - | 0.0 | 127 | 0.99 | 8 uses/wk; one avoided cold re-send ($1.17 at 150k) per 2 weeks pays | PAYS (8 uses/wk vs break-even 0.6) |
| 9 | max-buttons mod: cap.ts output cuts | 44 | - | 0.0 | - | 0.80 | weekly_report: 44 cuts (35 on, 9 tight) saved 114k tokens = $1.1/wk; Claude went back to 16 saved files (~$0.05 each = $0.8, this row's cost) | PAYS (+$0.3/wk net, thin) |
| 10 | Deferred-tool name list + ToolSearch description (~368 tok) | 150 | - | 0.0 | 368 | 0.78 | enables the deferral above | PAYS (enables +$17.2/wk) |
| 11 | Recurring notes: handoffs (20 written/wk, 36 Reads of 11 distinct = 55% read rate; 8 model-written) | 20 | - | 0.0 | - | 0.72 | see skill handoff; auto_note.py writes the rest at $0 tokens | UNKNOWN (55% read rate; test = does a 'read' handoff change the first 5 calls) |
| 12 | SessionStart(compact) -> after_compact.py | 139 | 3560 | 8.2 | 378 | 0.57 | re-injects 1,510 chars after each of 139 compactions/wk; value = re-reads of RULES_CARD/RESTART avoided, unmeasured | UNKNOWN (diff first-5-calls Reads after compact with vs without; ms from hook log, subprocess inside) |
| 13 | Custom skill: librarian (236 tok listing; duplicate file in .claude/skills, listed once) | 2 | - | 0.0 | 236 | 0.50 | 2 uses/wk over 1,220 unlisted skills; one use saves ~$0.3 of grepping = $0.6/wk | PAYS (thin: $0.6 vs $0.50) |
| 14 | SessionStart -> brain/pulse_brief.py | 290 | 200 | 1.0 | 135 | 0.49 | 36 Reads of handoff files/wk (11 distinct of 20 written = 55%); value per Read ~one saved ls turn ($0.03-0.05) = ~$0.5/wk | UNKNOWN (check how many of the 36 handoff Reads named a path only the brief showed) |
| 15 | Harness block: session_context (user email) 174 tok | 150 | - | 0.0 | 174 | 0.37 | no tool call needed the email in 7 days (not grepped exhaustively) | UNKNOWN (silence via mod trim.ts config for 1 week) |
| 16 | Custom agent: lean-reader (listing ~83 tok) | 50 | - | 0.0 | 83 | 0.18 | 50 spawns/wk; median $0.49 vs general-purpose $2.28 (agent_prices.txt) = $89.50/wk if general-purpose would have done the job | PAYS ($89.5/wk vs $0.18, counterfactual) |
| 17 | Custom agent: lean-worker (listing ~83 tok) | 29 | - | 0.0 | 83 | 0.18 | 29 spawns/wk; median $0.24 vs general-purpose $2.28 (agent_prices.txt) = $59.16/wk if general-purpose would have done the job | PAYS ($59.2/wk vs $0.18, counterfactual) |
| 18 | Custom agent: numbers-auditor (listing ~83 tok) | 3 | - | 0.0 | 83 | 0.18 | 3 spawns/wk; median $0.52 vs general-purpose $2.28 (agent_prices.txt) = $5.28/wk if general-purpose would have done the job | PAYS ($5.3/wk vs $0.18, counterfactual) |
| 19 | Custom agent: terms-reader (listing ~83 tok) | 1 | - | 0.0 | 83 | 0.18 | 1 spawns/wk; median $0.57 vs general-purpose $2.28 (agent_prices.txt) = $1.71/wk if general-purpose would have done the job | PAYS ($1.7/wk vs $0.18, counterfactual) |
| 20 | Custom agent: edge-adversary (listing ~83 tok) | 1 | - | 0.0 | 83 | 0.18 | 1 spawns/wk; median $2.01 vs general-purpose $2.28 (agent_prices.txt) = $0.27/wk if general-purpose would have done the job | PAYS ($0.3/wk vs $0.18, counterfactual) |
| 21 | UserPromptSubmit -> topic_switch.py | 868 | 179 | 2.6 | 113 | 0.15 | 119 fires, 18 nudges shown by Claude, 0 followed by /clear or handoff within 3 prompts. Best case 18 x (149k x $0.2/M x 21 replies = $0.63 - $0.09 fresh start) = $9.7/wk | UNKNOWN (measured 0 of 18; best case > cost so not 'never'; one more week of the same count) |
| 22 | SessionStart -> required_context_pointer.py | 70 | 294 | 0.3 | 94 | 0.09 | prints the required-context list (CLAUDE.md 'Where to look') | PROTECTED (named in CLAUDE.md) |
| 23 | Recurring notes: brain/savings (4 writes/wk, 4 files, 7.2 KB) | 4 | - | 0.0 | - | 0.06 | not auto-loaded; Max: written without asking | PROTECTED (Max's rule 2026-10-31) |
| 24 | PreToolUse * -> tv-guard/hooks/pre.py | 16,216 | 583 | 157.6 | - | 0.00 | 67 destructive-command blocks/wk (64+3), 0 tokens when silent; 2.6 h wall/wk | PROTECTED (tv-guard) |
| 25 | PreToolUse Bash -> escape_check.py | 4,924 | 208 | 17.1 | - | 0.00 | 109 blocks/wk of doubled-backslash heredocs (scan of tool_results) | PROTECTED (escape_check; Max rule in CLAUDE.md) |
| 26 | PreToolUse Edit|Write|MultiEdit|NotebookEdit -> type_guard.py edit | 2,740 | 261 | 11.9 | - | 0.00 | 0 blocks/wk. code-types-mode.json is {}; the prompt-side setter (type_guard.py prompt) is NOT registered anywhere; 0 marker prompts (#marvey/#trapsetter/#spatch/#type) in history.jsonl (2,257 prompts). Best case = $0: no path exists to a sticky type | CAN NEVER PAY |
| 27 | PreToolUse Read -> usage_hooks.py read | 3,041 | 244 | 12.4 | - | 0.00 | 41 refusals/wk (40 error + 1); est. 8k tokens kept out per refusal x $10.0/M - $0.03 refusal turn = ~$2.0/wk (estimate) | PAYS ($2.0/wk est.; cost $0 tokens) |
| 28 | PreToolUse Bash|PowerShell -> usage_hooks.py shell | 7,071 | 273 | 32.2 | - | 0.00 | refusals not separable from 10 'can't open file' errors in the same logs; 0 proven | UNKNOWN (grep tool_results for the shell refusal text for 7 days; if 0, remove) |
| 29 | PreToolUse Agent -> agent_price.py (built 10-31) | 173 | 190 | 0.5 | - | 0.00 | 6 price lines in 7 days (systemMessage to Max; model may not see it). Spawns/day: 10-30 31, 10-31 113, 11-01 8; deploy 10-31 21:23, too early to read | UNKNOWN (compare Agent spawns per session for 7 days before vs after 10-31 21:23; 1 min wall/wk, $0 tokens) |
| 30 | PostToolUse Read|Grep|Glob|WebFetch|WebSearch -> usage_hooks.py batch | 5,701 | 244 | 23.2 | 25 | 0.00 | streak of 8 one-tool read-only calls reached <=1 time/wk (max streak 12); best case 1 nudge x 4 saved round trips x $0.03 = $0.12/wk | UNKNOWN (leans remove: replay streak detector another week; if still <=1/wk, benefit <= $0.12/wk for 23 min wall) |
| 31 | UserPromptSubmit -> turn_log.py prompt + Stop -> turn_log.py stop | 1,736 | 190 | 5.5 | - | 0.00 | 33 TRANSCRIPT STOPPED/MISSING alarms/wk (28+5); backup of 847 sessions (3.0 MB); true vs false alarms not tested | UNKNOWN (leans keep: cost $0 tokens; test = diff alarmed sessions against real transcript gaps) |
| 32 | UserPromptSubmit -> handoff_watch.py | 868 | 190 | 2.7 | - | 0.00 | old TICK prompts reaching the transcript: 10-28 45, 10-29 28, 10-30 19, 10-31 1 (decaying); marks resumed handoffs for the brief | UNKNOWN (if TICK stays 0 for 7 days, only 'resumed' marking remains) |
| 33 | UserPromptSubmit -> auto_handoff.py (built 10-31) | 868 | 298 | 4.3 | - | 0.00 | 0 'auto-handoff' prompts found in history.jsonl; best case 8 uses/wk x ($0.09 model-written note avoided) = $0.7/wk | UNKNOWN (count real uses for 7 days; costs 4.3 min wall/wk, 0 tokens) |
| 34 | statusLine -> statusline.py (parts: model, folder, branch, ctx bar, cost, plan-limit left, mem/disk/audit warns, rent, cold $, /handoff nudge, calls/reply, FABLE flag, cache minutes, cold warning; writes limit_log.jsonl 279 lines) | 6,222 | 460 | 47.7 | - | 0.00 | 0 tokens, async; one avoided cold re-send ($1.17 at 150k) per 3 weeks pays | PAYS (cost $0.00; the calls/reply part is PROTECTED, Max rule 2026-10-31) |
| 35 | PreToolUse Write|Edit|MultiEdit -> no_test_weakening.py | 2,740 | 190 | 8.7 | - | 0.00 | 11 TEST_WEAKENING blocks/wk | PROTECTED (no_test_weakening) |
| 36 | PreToolUse Write|Edit|MultiEdit -> rule_gate.py | 2,740 | 223 | 10.2 | - | 0.00 | 10 held rule edits/wk (5+3+2) | PROTECTED (rule_gate; Max rule) |
| 37 | PreToolUse Bash -> judge_bash_guard.py | 4,924 | 184 | 15.1 | - | 0.00 | 6 JUDGE_READ_ONLY blocks/wk; keeps edge judges read-only | PROTECTED (trading-research integrity guard) |
| 38 | max-buttons mod: buttons (model menu, jump to prompt, file picker, skills browser, memo, prompt library) | 0 | - | 0.0 | - | 0.00 | no tokens, no hooks; 200 KB of TS loaded at start (load time not measured) | PROTECTED (Max's buttons; D172-class settings) - cost $0 |
| 39 | Skill library 1,220 skills + skill-maestro state (90 MB, not installed) | 0 | - | 0.0 | - | 0.00 | not listed, nothing fires | PAYS (cost $0.00) |
| 40 | schtasks ClaudeTranscriptArchive (daily 03:00, compact /exe:lzx) | 7 | - | 0.0 | - | 0.00 | 2.1 GB projects dir; LZX measured 4.3:1; Max rule (archive, never delete) | PROTECTED (Max's transcript rule) |
| 41 | schtasks ClaudeUnattendedAudit (daily 07:30) | 7 | - | 0.0 | - | 0.00 | last run 10-31 07:30: ok, 0 issues; shows 'audit N' on the statusline when not | UNKNOWN (log issues found per run for a month) |
| 42 | schtasks Autotrade* (Nightly, harvest-*, bar-snapshots, tv-forward-1h, mt5-terminal) | 0 | - | 0.0 | - | 0.00 | trading data | PROTECTED (trading; 0 Claude tokens) |
| 43 | Built 10-31/11-01: cache_keepalive.py (manual experiment) | 0 | - | 0.0 | - | 0.00 | 0 runs found; not scheduled | UNKNOWN (standing cost $0; keep until first night's limit_log check) |
| 44 | Built 10-31/11-01: cost_truth.py, usage_meter.py, limit_fit.py, token_backtest.py | 0 | - | 0.0 | - | 0.00 | on demand only; they found the $17/wk deferral and 6% start-context share | PAYS (cost $0 standing) |
| 45 | Built 10-31/11-01: plan_toc.py (PLAN_TOC.md) | 0 | - | 0.0 | - | 0.00 | PLAN.md read 485x in 16 days before; Max rule: Grep PLAN_TOC then slice | PROTECTED (Max rule) |
| 46 | Built 10-31/11-01: memhalt.ps1, auto_note.py, copy_handoff.ps1 (used by auto_handoff) | 0 | - | 0.0 | - | 0.00 | $0 standing | UNKNOWN (no use found this week) |
| 47 | Built 10-31/11-01: brain/ideas usage-atlas + prompt-colosseum (experiment folders) | 0 | - | 0.0 | - | 0.00 | $0 standing; results.jsonl 487 KB | PAYS (cost $0 standing; build cost sunk, not attributable) |

## CAN NEVER PAY: best case and exact removal

### PreToolUse Edit|Write|MultiEdit|NotebookEdit -> type_guard.py edit
- Cost: $0.00/wk in tokens (it prints nothing), 2,740 fires x 261 ms = 11.9 min wall/wk, plus one more process spawn on every edit.
- Best case: the hook only blocks edits while a sticky type is set. The only setter is `type_guard.py prompt`, which is not registered in either settings file (checked: ~/.claude/settings.json hooks, .claude/settings.json hooks, max-buttons hooks.json). code-types-mode.json is `{}`. Zero marker prompts in 2,257 history lines. Even if Max hand-edited the JSON, the benefit is blocked edits Max himself would not ask for. Best-case benefit = $0.00/wk; cost > 0 forever.
- Removal (reversal-safe): Move the PreToolUse entry with matcher "Edit|Write|MultiEdit|NotebookEdit" (~/.claude/settings.json lines 113-122) to brain/_archive/settings-block_type_guard_edit.json. Lost: edit-scope enforcement for sticky code types marvey/trapsetter/spatch, which cannot be switched on today. Undo: paste the block back. The script stays in skill-library/code-types/.

## Totals

- Standing bill of every row above that has a token cost: $33.96/wk = 2.3% of $1,500 list/wk (4.3% of the $786 I measured).
  - PROTECTED rows (cost stated, never proposed): $12.60/wk.
  - UNKNOWN rows: $4.66/wk; of which lean remove after one more week of the named test: $0.15/wk.
- CAN NEVER PAY removals now: 1 item (type_guard edit hook) saves $0.00/wk = 0.00% of $1,500, and 11.9 min of wall time per week.
- Upper bound if every UNKNOWN row flagged 'leans remove' also went: $0.15/wk = 0.01% of $1,500.
- Whole start context now 10,257 tokens (mod_lab) = about $31/wk, 2.1% of $1,500; it was 15,858 (about $48/wk) before the mod's trim. The standing machinery is not where the $1,500 goes: output, 1 h cache writes and general-purpose fan-out ($361 of 125 spawns in agent_prices.txt) are.

## Gaps
- No hook-by-hook latency log exists; durationMs in transcripts is unusable (hook_success shows 20-200 s values). ms are re-timed samples.
- Subagent start context assumed equal to the main one; not measured.
- Items already removed this week and not counted: ruflo plugin hooks (740 fires at 2.7-3.7 s), maestro whisper, compact_warn, moment_whisper, pulse.ps1.
