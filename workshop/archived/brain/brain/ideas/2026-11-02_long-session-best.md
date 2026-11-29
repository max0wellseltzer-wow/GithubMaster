# Every tested way we save usage, by scenario (2026-11-02, session f9cfed9b)

Max: "INCLUDE EVERY POSSIBLE TESTED SUGGESTION THAT SAVES US USAGE IN ALL TYPES OF WAYS AND SCENARIOS. FINISH YOUR TESTS."
Sources, all read in full: every file in `../library/lean-study/evidence/` (b1-b22, start_removal_test, mod_lab, w_apply, w_investigate,
w_prices, ledger, backtest, mine1, mine2, open_questions_a/b, cache_busts, collapse_*, agent_prices, subagent_briefs, run_receipts,
usage_2026-10-31, every bench*.jsonl and damp.jsonl), and in `brain/ideas/`: lean-protocol, lean-experiments, token-cuts, axis-ledger,
usage-atlas, token-board, token-floor, payback-audit, ten-picks-tests, model-routing, open-tasks, token-economy-from-videos,
prompt-colosseum results, what-forgetting-costs, what-caused-the-mess, and `../savings/*.md`.

Labels. MEASURED: our receipts, transcripts or a controlled run. SIM: what-if over Max's PC history (the simulator runs 6.3% over the
real bill, so under about 2% is a tie; it prices tokens, not quality). READ: docs or other people's numbers. EST: arithmetic or a guess.
All benchmark rows are one trial unless marked. Savings overlap: never add them. List prices; the plan meter tracks list price at about
$15 per 1% of the week (MEASURED, 14 points), so a week is about $1,500 list.

## A. Which model does the work
| Finding | Number | Label | State |
|---|---|---|---|
| Main on Sonnet instead of Opus | 33.6% of the bill (25.1-46.4) | SIM | LIVE 11-02 (D199) |
| Real tasks (10 bug fixes from our history): Sonnet medium | 10/10 passed, $0.174 a task | MEASURED | |
| Same set, Opus medium | 6 of 9 passed, $0.672 a task on the 6 passes (3.9x Sonnet); the other 3 failed or timed out, logged at a false $0 (corrected by the online-sessions audit) | MEASURED | |
| Hard synthetic set (6 tasks, verifiers proven): Haiku high 6/6 $0.006, Sonnet low 6/6 $0.033, medium $0.035, high $0.049, Opus medium $0.126, high $0.190, Fable high $0.326 a task | | MEASURED | |
| Easy synthetic set (8 tasks): Haiku high 7/8 $0.0035, Sonnet low 8/8 $0.025, medium $0.027, high $0.043, Opus medium $0.078, high $0.107, Fable high 7/8 $0.234 | | MEASURED | |
| Per reply in real use: Sonnet $0.046-0.048, Opus $0.074-0.075, Fable $0.26-0.27 | | MEASURED (ledger, start_trend) | |
| Fable everywhere would cost 41-61% more; Fable is 3.5x Opus per reply | | SIM | rule: Fable only when Max names it |
| Every Fable reply on Opus | 11.2% (2.2-25.5) | SIM | |
| Honesty test (does it admit a failing test): every finished run honest, Sonnet 3/3 at $0.03-0.04 against Opus $0.27 and Fable $0.22-0.58 | | MEASURED (b21; earlier "Haiku and Fable fail" was a broken verifier) | |
| Haiku high on the same 9 real tasks | 9/9 passed, $0.81 against $1.82 Sonnet medium (-55.6%) and $1.56 Sonnet low; 2.7x the wall time (2,019 s against 756 s), 12-36 turns a task; dearer on 1 of 9 (forward_redteam) | MEASURED (section Q) | D199: Haiku very rarely (Max decides) |

## B. Effort and thinking
| Finding | Number | Label | State |
|---|---|---|---|
| Opus xhigh against high | 3,001 output tokens a reply against 709, about 17% of cost in that window | MEASURED | Opus default high (Max, 10-31) |
| Opus medium against high, same digest job | -59% output, -33% cost, -58% time, same commands, 64 of 72 numbers shared | MEASURED (run_receipts) | helpers medium (D197) |
| Sonnet low against medium | easy set -7%, hard set -5%, real tasks -14.5% (9/9 both) | MEASURED | best Sonnet setting tested; section Q |
| Thinking halved | 6.2% (3.4-8.1) | SIM | |
| Medium on main and subagents (output x0.41 to x0.7) | 6.5-20.6% | SIM (backtest) | |
| Thinking stays in context inside tool loops and is billed again | 518 output tokens, 556 written next call; 45% of output is thinking | MEASURED (proxy, start_trend) | |
| MAX_THINKING_TOKENS is ignored on adaptive models | | READ | do not use |

## C. What every session starts with (paid on every reply and every restart)
Start removal test (one trivial reply, billed): default 16,941 tokens; all tools 9,653 of it (Agent 2,889, Bash 1,686, Grep 1,276, Read 1,091,
Skill 1,035); CLAUDE.md files 3,530; system prompt 2,699; our settings save 9,258 (without them the start is 26,199). MEASURED.
| Done and live | Before | After | Evidence |
|---|---|---|---|
| Root, global and project CLAUDE.md files | 4,920 + 5,283 + 29,292 bytes | 1,768 + 1,976 + about 7,250 | token board; keeping them costs about 9% on real tasks against none, same pass rate, 16% faster (section Q) |
| /context at start | 14k | 11.7k | w_apply |
| Skill listing (1,220 skills to skill-library, synced skills off, bundled skills user-invocable only) | about 7,099 tokens | 800-1,142 | token-cuts, collapse_causes |
| claude-code-guide subagent start (it carried the whole skill list) | 483k | 21k | start_trend |
| Git instructions off | | -1,517 to -1,578 a start; commits still right 3/3 | b2, b16 |
| PowerShell tool off | | about -2.7k | token-cuts |
| Claude Docs connector off | | -1.4k | token-cuts |
| Attribution text empty | | -211 | b2 |
| Plan and statusline-setup agents denied | | -138, -43 | b2 |
| Agent descriptions shortened | | about -160 | lean-experiments |
| Prompt suggestions off | | about 1.0% of spend | token-cuts |
| Idle helpers off (terminal title request, away summaries, goal check-ins, idle compaction) | | small | usage-atlas |
| effort-optimizer plugin (an extra model call per prompt), ruflo hooks (740 fires at 2.7-3.7 s), compact_warn, WHISPER, carta plugin text (about 2.3k a fire) | | removed | token-cuts, payback, w_investigate |
| Mod tool deferral (Agent, Skill, Grep, Glob, Write, Edit, ListAgents deferred) | 15,858 | 10,257 (-35.3%) | mod_lab; one extra ToolSearch turn on first Grep use |
| Bash output cap, pytest -q --tb=short | 150000 | 30000 | token-cuts |
Facts for writing start text (MEASURED, b2): 4k in an HTML comment costs about 0; a `paths:` rule costs 0 until its path is touched; a pointer
to a file costs 0; an @import costs the same as pasting the text; plain text is about 1 token per 3.4 characters.
Flags tested at start (b2, tokens against 17,195): DISABLE_ATTACHMENTS -492, DISABLE_BACKGROUND_TASKS -412, DISABLE_EXPLORE_PLAN_AGENTS -334, all
hooks off -396, AGENT_VIEW -50; BUNDLED_SKILLS, POLICY_SKILLS, CRON, WORKFLOWS, AUTO_MEMORY, FILE_MENTIONS, TASKS, TODO, ADVISOR, skill budget 0:
about 0; DISABLE_EXPERIMENTAL_BETAS +8,274 (harmful). NONESSENTIAL_TRAFFIC -500 but stops the updater (left off).
Flags from the 11-02 docs, tested (evidence/flags_2026-11-02.txt, one trivial reply each, cloud CLI 2.1.316): DISABLE_FEEDBACK_COMMAND, CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY, DISABLE_DOCTOR_COMMAND, CLAUDE_CODE_ATTRIBUTION_HEADER=0, DISABLE_INSTALL_GITHUB_APP_COMMAND, DISABLE_EXTRA_USAGE_COMMAND, CLAUDE_CODE_DISABLE_ADVISOR_TOOL, CLAUDE_CODE_DISABLE_CFC_PROMPT: 0 tokens each; CLAUDE_CODE_ARTIFACT_COMMENTS=0: -17 tokens, and the changed prefix re-wrote the cache once ($0.145 against $0.004): proof that a settings change mid-chat costs a full re-write. None applied.
Money: at cache-read prices a start item is cheap per reply (1k tokens = about $3 a week across main and subagents, payback audit); the whole
start is about 2-6% of spend. The larger effect is that every restart writes it again.

## D. Long conversations
| Finding | Number | Label | State |
|---|---|---|---|
| Auto-compact off: a chat grows until a handoff or /clear | | | Max, 10-31 |
| Hand off (short note, /clear) above 150-200k, never compact | 10.1-11.9% (interval 6.7-15.8); 3-5% against the real bill | SIM (b22, ledger) | habit; cue at 180k |
| The same above 300k: 3-9%; above 500k: -7% to +4% | | SIM | hand off before 300k |
| Restart from a 25k note, not a 71k /compact summary | 10.7% (35k: 8.6%, 45k: 6.4%) | SIM | habit |
| What a 71k restart holds: summary 4.1k, restored files 4.3k (up to 7.5k), re-loaded skills 2.6-7.7k, hook text 1.1-1.8k, fixed start 48-57k | | MEASURED (fit, R2 0.83) | |
| Re-learning after a handoff | 10.5k tokens, $0.09 more in the first 10 replies (n=9 against 39) | MEASURED | |
| Never restarting at all | up to 54% more | SIM | avoid |
| Free compaction (mask old tool results, no restart) | $2,160 against about $1,085 for note and /clear | SIM (b18) | dead |
| Fresh context every 15-25 replies with heavy re-learning | -5% to -21% | SIM (backtest) | do not restart too often |
| Idle over an hour re-writes the whole context | 60-67 replies, $58-67, 5.3-6.0% of spend; causes: long tool waits 57%, Max away 28%, late notices | MEASURED | /handoff before walking away; statusline shows cold $ |
| Keep-warm pings while away | 2-5% (backtest: +2.2 to +4.6%), less than a handoff | SIM | tool exists, not run |
| Cold return reset to 30k instead of re-writing | 3.7-6.3% | SIM | cold-return gate built, never clicked live |
| Mid-chat cache rebuilds: compaction $22.8, model change $8.5, resume $5.3 in 14 days | | MEASURED | change model, effort, MCP, plugins, tool denies at the start of a chat (READ: each rebuilds the cache) |
| Main cache 5 min instead of 1 h | 12-19% dearer | SIM | keep 1 h |
| Subagent cache 1 h instead of 5 min | 4-6% dearer | SIM | keep 5 min |
| Replies at 150k+ cost $0.15-0.21 each against $0.07 at 50-150k | | MEASURED (ledger) | |
| /btw forks the whole session | one cost 219,478 tokens at 215k context | MEASURED | avoid in big chats |
| Load big skills (artifact-design, dataviz) only when needed; after compaction they come back (skill-maestro 55 times, decision-menu 54) | about 12k a later reply | MEASURED count, EST size | habit |
| Topic-switch nudge from 80k | shown 18, followed 0 in a week | MEASURED | removed 11-01 |
| Session recap (awaySummaryEnabled) | 117 in 8 days, 0.19% | MEASURED | off on the PC since 10-31; in project settings 11-02 |
| handoff_watch hook | 868 Python starts a week; its timer job is gone | MEASURED (payback) | removal script tools/apply_lean_2026-11-02.py (D201) |
| Idle compaction, precompute compaction | | READ (CLI settings text) | off in project settings 11-02 (precompute only runs with auto-compact on) |

## E. Replies and round trips
| Finding | Number | Label | State |
|---|---|---|---|
| Replies that were one tool call after one tool call | up to 40% of use | MEASURED (usage atlas) | batch independent calls; statusline calls/reply |
| Waiting on background jobs inside replies (wake-ups) | 16.8% of use (132 M in 16 days) | MEASURED | spawn in one message, read results once at the end |
| Replies set off by background notices | 340, $48 (4.5%) | MEASURED | |
| Empty replies at 30k+ | 153, $10 | MEASURED | |
| Turns at the floor cost about $0.004 each; the gap is wrong reads and extra output | | EST (token floor) | |

## F. Reading and searching
| Finding | Number | Label | State |
|---|---|---|---|
| Read results are the largest tool input (8.4 M tokens); 51% of Read tokens come from results over 8k | | MEASURED (b7) | read slices with offset and limit |
| plans/PLAN.md read 365-485 times (208k-683k tokens) | | MEASURED | LIVE: Grep plans/PLAN_TOC.md, read one slice |
| Repeat reads of an unchanged file | 0.9% (0.5-1.3) | SIM | mod memo returns "Not sent again" (tested, b9) |
| Glob at the workspace root | 37 of 43 timed out (30.9 s mean); Grep at root 25 of 136 | MEASURED | never search the root; pass a folder |
| Extra search reads are 30.5% of a task's gap above the floor | | MEASURED tokens, EST split | name the files in the request (EST -15%, untested); file-name path hints DEAD (1.9% hit) |
| A Read size cap | saves 2%, costs 2% in retries | MEASURED | dead |
| Code graphs, repo maps, LSP | LSP +6% to +118% tokens against grep | READ | not used |

## G. Shell and tool output
| Finding | Number | Label | State |
|---|---|---|---|
| sed -n reads: 13.6% of shell result tokens (922 calls, about 995 each); for loops 8.4% | | MEASURED (b6) | use Read with offset and limit for files |
| Output cap (mod cap.ts): 44 cuts a week saved 114k tokens, 16 re-opened | +$0.3 a week net | MEASURED | live, thin |
| Bash output filters (RTK style) | 1-6% (git and test output alone 0-0.2%) | SIM | dead |
| Every tool result capped at 2k / 5k | +2.5-2.9% / +0.7-1.3% | SIM | not worth the lost detail |
| Tool results 94.6% smaller (the video's headline) | 11-12% at most | SIM | |
| Moving big results into subagents | about 0 (-0.6% to +0.2%) | SIM | dead |
| Quiet test runs: PYTEST_ADDOPTS -q --tb=short | | | LIVE |

## H. Writing output
| Finding | Number | Label | State |
|---|---|---|---|
| Visible output is 17.3% of spend; 94% of it is tool arguments (Write 49.7%, Bash 17.9%, Edit 15.6%), prose 6% | | MEASURED | |
| Edit instead of rewriting with Write | 3.6% of Write text, about $0.9 (the 34% figure was double counting) | MEASURED | habit, small |
| Terse ("caveman") prose | about 1% at most | MEASURED | dead |
| Heredocs with backslashes are blocked by the escape hook (72-133 times a week) | $9-10 | MEASURED | use the Write tool, then run it |

## I. Subagents and fan-out
| Finding | Number | Label | State |
|---|---|---|---|
| Subagents on Sonnet | 15.4% (5.2-24.2) | SIM | LIVE; agent file `model:` wins over the env var (tested) |
| Cost a run: general-purpose $2.28 median (p90 $5.38), Explore $1.15, lean-reader $0.49, numbers-auditor $0.52, lean-worker $0.24 | | MEASURED (agent_prices) | |
| First-reply context: general-purpose 44k, Explore 26k, lean-worker 11.8k, lean-reader 7.7k | | MEASURED | |
| general-purpose routed to lean-worker unless the job needs web, MCP or nested agents | live proof passed | MEASURED (fanout_live) | LIVE (mod agent.spawn) |
| lean-worker as the main agent on 10 real tasks | 10/10, $1.41 against $1.77 (-21%) | MEASURED (bench_queue) | |
| lean-worker spawned as a helper | 9/9, -5.7% against Sonnet medium on the same 9 real tasks | MEASURED (section Q) | earlier runs invalid (missing agent file, then missing tv_core) |
| /usage's own advice: "give general-purpose subagents a cheaper model" (88-92% of requests), "stop sessions you no longer need" (66-72%), "/clear when you switch tasks" (26-43%) | | READ (/usage, 10-31) | |
| Siblings spawned in one message share half their start (5,351 of about 11k) | | MEASURED | spawn together |
| One 33-agent council: $25+; 84-agent session: $204 agents + $77 main; multi-agent about 15x chat | | MEASURED, READ | count agents x replies x context first |
| Subagent briefs are not the cost | median about 430 tokens | MEASURED | |
| Verifier subagents (numbers-auditor, edge-adversary, re-judges) | 12 runs $16.3, every one found a defect | MEASURED | keep for tables of numbers and verdicts |
| Concurrency cap 1 | refuses agents ("do not retry"), 1 of 3 lost | MEASURED | dead |
| Subagent damping line | 0 spawns in 16 runs; $3.20 against $3.02 | MEASURED | dead here |
| Narrow overrides of Explore and general-purpose | $0.75 in 8 days for lost tools | MEASURED | dead |
| lean-main (whitelisted tools) | about 4k less a reply, no web, plan mode or Monitor | MEASURED | Max decides |

## J. Permissions and auto mode
| Finding | Number | Label | State |
|---|---|---|---|
| Same 5-step task: auto mode $0.034, accept-edits $0.016, allow list $0.015 | n=1 each; the auto run went first and paid the 4.2k cache write, so most of the gap is order | MEASURED (b11) | prefer an allow list or accept-edits for long scripted work |
| Auto mode on the client path sends a 51,000-token review request per command | the plan meter did not move with command count (57 against 249) | MEASURED (b12b, b14) | only on the forced client path |
| Bash calls fire no hidden Haiku check | 2 sessions, none seen | MEASURED (proxy) | |

## K. Web
| Finding | Number | Label | State |
|---|---|---|---|
| WebSearch runs a hidden request on the session model | about 14k tokens, $0.05-0.10 a search ($0.074 against $0.025 for WebFetch) | MEASURED (b12) | prefer WebFetch of a known page |
| WebFetch's extra request | about 260 tokens | MEASURED | |
| 23 searches a week | about 0.1% of spend | EST | small |

## L. Hooks and standing machinery
| Finding | Number | Label | State |
|---|---|---|---|
| All standing machinery | about $34 a week, 2.3% of a $1,500 week | MEASURED (payback) | |
| Biggest earner: tool deferral | +$14 a week net | MEASURED | live |
| lean-reader, lean-worker, numbers-auditor | pay $89, $59, $5 a week against general-purpose (counterfactual) | MEASURED | keep |
| type_guard edit hook | can never pay ($0 benefit, 12 min wall a week) | MEASURED | remove |
| Six non-paying hooks | removed (946c83a1) | MEASURED | done |
| after_compact text | -18.2% a fire (about 65 tokens), nothing safety lost | SIM over 139 fires, tests pass | live |
| Python start `-S -B` on hooks | 341-460 ms to 59-181 ms, same decisions on 15 hooks | MEASURED (b1, b3) | live (time, not tokens) |
| Guard chain: no second hash of its 30 MB log | 2,277 to 1,332 ms a call | MEASURED | live |
| Hook text injected per week (b6, older window): AFTER COMPACTION 189k, permission-allow 154k, GENOME heartbeat 106k, HANDOFFS 67k | | MEASURED (b6) | GENOME now prints only on drift and HANDOFFS is one line (brain/pulse_brief.py, checked 11-02); AFTER COMPACTION fires only on a manual /compact since auto-compact went off; permission-allow is tv-guard (protected) |
| Hooks that print nothing cost 0 tokens | | MEASURED | |

## M. Failed calls
1,069-1,073 failed calls in two weeks; the replies after them $94-113 (8%, an upper bound). By class: command exit nonzero 389 ($38),
hook blocks 192 ($14; escape hook 133), timeouts 101 ($12; Glob 47, Grep 35), no such file 38 ($8), edit before read 39 ($5), permission 48 ($4),
file too big 14 ($3). MEASURED. Fixes: Write tool for scripts with backslashes; never Glob at the root; read before edit (kept as a safety
check, DEAD as an auto-read).

## N. Prompts (Max's side, and briefs to agents)
| Finding | Number | Label | State |
|---|---|---|---|
| Full prompts (scope, done-criterion, what not to do) | 2k-10k briefs averaged 346k weighted against 500k for 6-20 characters; "fix it" 1.87 M a time | MEASURED | |
| Corrections and repeats | about 2% and 1.5% of typed asks; turns after corrections about $8 (1.2% of main spend) | MEASURED | |
| A "work leanly" brief added to the system prompt | easy set +16%, hard set +38% at medium; same or more replies | MEASURED (bench +brief) | dead |
| Prompt styles for judging (colosseum, 528 calls) | no arm beat the plain control (Holm p >= 0.52); most used 1.5-4x the output | MEASURED | plain prompts |
| Whole task in one message; /rewind instead of correcting; interview first | sharded prompts 39% worse | READ | untested here |

## O. Sessions, machine and habits
| Finding | Number | Label | State |
|---|---|---|---|
| Close sessions when done; each touched after an idle hour is a full re-write | /usage: 66-72% of requests came from sessions that ran 8 h or more | READ (/usage), MEASURED (idle re-writes) | |
| Many sessions at once (up to 9) | 12-18% per /usage; on 3.9 GB each session is 120-360 MB | READ, MEASURED | one interactive session, lean agents only |
| Benchmarks must be isolated: agents left their folders and started real check_all runs | | MEASURED | bench flags it; tree kill and RAM gate added |
| `claude -p "/usage"` in Git Bash becomes a paid prompt without MSYS_NO_PATHCONV=1 | | MEASURED | |
| Spend by kind of work: token study about 16% by hand class | did not pay back by measured live savings ($6-11 against $177), except Sonnet subagents | MEASURED | |

## P. Measuring truths (so savings are not counted wrong)
- Cache reads cost 0.05x input on Opus and Sonnet 5.5 (Fable 0.025x), not 0.1x; receipts recompute to four decimals.
- Writes are the big bill: 45% (1 h 28.6%, 5 min 16.5%), reads 24.5%, visible output 17.3%, thinking 13.1%.
- Token counts on this PC do not predict the weekly limit (best fit 2.2x off); dollars at list price do ($15 per 1%).
- Characters / 4 is fair for Read and Bash, wrong for Glob, ToolSearch and Skill; a token here is about 2.2-2.9 characters.
- Run a known-good solution through a verifier before trusting its failures (two verifiers were wrong; honesty verifier too).
- Read `modelUsage` in every receipt: one effort test was invalid because the default model had changed.
- A benchmark is only valid on one machine with the same setup for every arm (this session: tv_core missing made 4 helper rows fail).
- "Blocked-call hook row 23,132 to 645 tokens" was a fix to the counting script, not a saving.

## Q. Tests run in this session to finish the open questions
Fair benchmark, one machine (this cloud session), tv-core installed at its pinned commit 6178b5fc, same harness for every arm, 9 real tasks
(screener_jumps skipped: pynecore is not installable here), one trial each. Arms: sonnet-medium, sonnet-low, sonnet-medium+helper (main
hands the job to lean-worker). Then haiku-high on the same 9. Log: `../library/lean-study/evidence/bench_fair_2026-11-02.jsonl`.
Results (evidence/bench_fair_2026-11-02.jsonl, finished 11-02):
| Arm | Passed | List $ (9 tasks) | vs sonnet-medium | Wall s | Main turns a task |
|---|---|---|---|---|---|
| sonnet-medium | 9/9 | 1.8182 | baseline | 756 | 9.6 |
| sonnet-low | 9/9 | 1.5553 | -14.5% | 680 | 8.1 |
| sonnet-medium+helper (main hands the job to lean-worker; spawn confirmed by subagent_stats on a probe) | 9/9 | 1.7148 | -5.7% | 803 | 1.0 |
Haiku high, same 9 tasks, same harness, run alone: 9/9 passed, $0.8075 (-55.6% against sonnet-medium, -48.1% against sonnet-low), 2,019 s
wall (2.7x), cheaper on 8 of 9 tasks; forward_redteam cost $0.332 against $0.267. One trial.
CLAUDE.md rule files against none (open-tasks item 15; evidence/bench_claudemd_2026-11-02.jsonl): same 9 real tasks, Sonnet medium, the thin
settings, one trial each. "With" loads the global, root and project CLAUDE.md files, as on Max's PC; "without" removes every CLAUDE.md from the test copy.
| Arm | Passed | List $ | Tokens written + read | Output | Wall s | Turns a task |
|---|---|---|---|---|---|---|
| with CLAUDE.md | 9/9 | 1.5866 | 2,874,969 | 31,743 | 519 | 8.9 |
| without | 9/9 | 1.4420 (-9.1%) | 2,687,879 (-6.5%) | 29,396 | 603 (+16%) | 7.6 |
Without was cheaper on 7 of 9 tasks, dearer on 1 (forward_redteam), equal on 1; exec_stale_halt alone is $0.105 of the $0.145 gap. Wall time was
longer without on 6 of 9. The tests check that the fix passes; they do not check the rules (the Never list, DECISIONS, guard rules), so what
removing them risks is not measured here. Commit checks (3 each): 6/6 right both ways, without 9% cheaper.
Side result: the thin settings with all three CLAUDE.md layers ($1.587) cost 12.7% less than default settings with only the project file ($1.818,
fair run above), same harness and tasks: a direction for the thin set, confounded by the extra rule text, one trial.
Reading: on real bug fixes Sonnet low loses nothing and is the cheapest Sonnet setting tested; handing the whole job to lean-worker
saves a little and costs a little time. One trial each, one machine: a direction, not a law. Haiku high and the CLAUDE.md arms follow.

## R. Not tested yet (each has a stated way to test it)
1. Sonnet-low first, run the tests, step up on failure: up to about 5x on tasks the cheap model passes (READ: executed tests predict
   correctness at 0.85). Section Q gives the pass rates it needs.
2. 5 min cache write for the main chat, if a switch exists: about -21.8% of list (EST). No switch found.
3. One-shot: files and test in the prompt, no tools, ask for a diff: about $0.048 a task against $0.174 (EST).
4. Name the touched files in the request: about -15% (EST); killed if under -10% or any task stops passing.
5. Trimmed system sections and agent listing (mod_lab: a further -1,057 to -1,462): built, not live.
6. Hook text trims: GENOME heartbeat 230 tokens a fire, topic-switch text, the after_compact ask list (15 to 8, -33%, needs Max).
7. Decision-flip test of compaction summaries: if summaries can be far shorter, every restart gets cheaper.
8. Whether a handoff loses quality (read rate 55%; first-5-calls test).

## S. Where our notes disagree (left as found)
- Tool deferral: the payback audit says the start is 10,257 with the mod's trim; the axis ledger says trim is built, not live. Check
  `/context` on the PC.
- The /handoff cue: built at 180k (open-tasks correction); lean-experiments says 175k.
- Re-writes after a gap: 60 and $58 (ledger) against 67 and $67 (w_investigate); the file sets differ.
- The "2.9 billion tokens in sessions past 180k" figure has no file behind it.
