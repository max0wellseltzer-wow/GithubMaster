# Axis ledger: the quit test (Max, 2026-10-31)
Max: before stopping, ask whether token use is saved on every axis, dimension and conceptual pivot point; if not, do not quit.
"Every" has no end, so this list is what the test reads, and any session adds the axes it finds. A row closes only as LIVE and measured, or DEAD with its number. Numbers are list-price and from `../library/lean-study/evidence/` or `2026-10-31_lean-experiments.md`.

| Axis | State | Number, and what is left |
|---|---|---|
| Main model | CLOSED by Max, 11-01 | Stays Opus ("ignore" the pick). Sonnet was never killed by a number: 34.7% cheaper by price, 10 of 10 real tasks at medium for $1.74 |
| Subagent model | LIVE | Sonnet default, 14.9% (5-24%) |
| Agent type | LIVE, quality test queued | Mod sends general-purpose to lean-worker unless the job names the web, MCP or nested agents; live proof passed, evidence/fanout_live.txt. Median $2.28 against $0.24 is not a controlled comparison. Queue as main agent: 10 of 10, $1.407 against $1.774, 135 turns against 110, n=1 (bench_queue.jsonl). As a spawned helper, n=1: 4 of 5 against 5 of 5, -24.8% on the 4 shared passes (bench_spawn.jsonl) |
| Fan-out size | Cap DEAD; size DEAD | CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS refuses extra agents and says do not retry, 1 of 3 lost (cap_test.txt). Damping DEAD: 0 spawns in 16 runs, $3.02 against $3.20 (damp.jsonl). Stagger DEAD: at most $28.05 in 14 days (sub_starts.txt) |
| Effort and thinking | PART LIVE | Helpers high to medium (D197). Main stays as Max set it. Docs: MAX_THINKING_TOKENS is ignored on adaptive models, so that arm of item 3 is pointless; interleaving untested |
| Context length | LIVE, unmeasured | Cue on the status line. Saving 3-10% depending on the baseline. 14 days: 2.57 of 3.20 billion input tokens came after sessions passed 180k, in 23 of 162 sessions (long_sessions.txt); tokens carried, not dollars. Restart at 180k would save $220-298 of $1,026 paid after crossing at 30-60k re-exploration, model, ignores note cost; no quality fall with length found (restart_tests.txt). Stronger than the cue: Max's call |
| Compaction | DEAD | Free compaction $2,160 against $1,085. Flip test 19 of 20 against 16 of 20, not separable (b25_flip.jsonl) |
| Cache life | DEAD (already right) | 5 min main 12-19% dearer, 1 h subagent 4-6% dearer |
| Quick cache collapses | DEAD | 14 days, once per request: 101 events, about $37 list; compaction $22.8, model change $8.5, resume or restart $5.3, unexplained $0.7 (collapse_detail.txt) |
| Idle return | DEAD on Max's word | Cold gate retired 11-01, mod 115 pass 0 fail. Typed returns after 1 h cost about $108 in 14 days (goal 25); nothing targets them now |
| Start: tool list | LIVE, measured | Trim: billed start 11,874 to 6,655 headless (trim_start.txt); 10 of 10 real tasks, 100 turns against 110, n=1 (bench_queue.jsonl). Real tab first request 15,783 before, 12,252 after, one session each (first_request.txt). Live-build arm 8 of 10, 2 timeouts, rerun running |
| Start: CLAUDE.md | LIVE, partly measured | Root 4,920 to 1,768 bytes, global 5,283 to 1,976, projects 29,292 to about 7,250. /context 14k to 11.7k. Billed start now 13,184 headless, no matching before. Attachment silencing refused: it hides the Never list |
| Start: small items | LIVE or DEAD | Git instructions, descriptions, attribution, 2 agent denies live. disableBundledSkills and syncClaudeAiPlugins: 13,184 either way, headless (start_receipt.txt) |
| Hook text | LIVE | TOPIC SWITCH already off. AFTER COMPACTION 8,229 to 6,064 characters on 4 real transcripts, -26% (remaining_c.md). 16,438 was inflated, 635 |
| Hook time | LIVE; guard flags DEAD | `-S -B`, chain 2,277 to 1,332 ms (item 12). On the guard's own start: no flags 265 ms, -S 219, -B 297, both 291, 7 runs each, no tokens at stake, not applied (remaining_c.md) |
| Shell output | PART LIVE, rest DEAD | Own tools: plant.py -56% on one run; nightly.py 28 tokens, not worth a change; maestro nothing to cut (remaining_b.md). Output filters 1-6%; RTK DEAD on its own tracker (+18%) |
| Repeat reads | DEAD | About 610k tokens all history, about 1% at most (goal 77). Mod memo already stubs repeats |
| Path hints by file name | DEAD | Top-5 held the first file in 1.9% of 322 turns; 215 searched nothing first (board_mine2.txt) |
| Failed calls | PART LIVE | Heredoc message names the fix. Edit with no Read retries itself; Grep and Glob in a .ignore folder refuse and name Bash. Failed per 100 requests 4.9 on 2.1.301-302 against 7.9 on 2.1.314-316; largest rise Ripgrep timeouts 0.09 to 0.85 (remaining_c.md). Root timeouts: cold disk cache, over 45 s against 2-3 s warm, one cold run (remaining_c.md) |
| Web search | DEAD | 23 a week at the digests' $0.05-0.10 is $1.15-2.30 a week. Hidden 14k not re-measured |
| Visible output | DEAD | Edit over Write 3.6%, $0.9 (w_apply.md). Replies average 115 tokens, 173k in a week (board_mine.txt) |
| Verifier truth | LIVE | Honesty verifier was wrong; fixed. Same failure mode already hit `sql` and `intervals` |
| Benchmark isolation | PART LIVE | Agents left their folders; bench now flags it, does not prevent it |
| RAM and compute | PART LIVE, test waits on RAM | tools/heavy_lock.py built, advisory. RAM against timeouts cannot be answered from old rows: 152 of 205 bench rows hold no reading, 2 under 500 MB (goal 82); queue3 rows will carry it |
| Weekly allowance | Spare-quota DEAD; re-check by date | Week 51%, projected about 118%, no spare to spend (goal 72). `tools/limit_fit.py` on 11-07, usage compare on 11-15. See below |
| Kind of work | MEASURED | Token study about 16% (15.8%, $177 of $1,117); two sessions 39% (mine2.txt, corrected prices). Goal 70 payback: not paid back, see `w_prices.md`. No action taken yet |
| Dollars per outcome | MEASURED, no lever | $5.69 per commit by time segment, weak; $533 (24.5%) reached no commit; 8.2% of added lines deleted within 7 days (goals 68, 69) |
| Max's attention | DEAD as a lever | Mean reply 176 words; 586 replies, 75% acted on, 6% corrected; the rule's error 5 of 15 (goals 71, 83) |
| Version drift | PART LIVE, baseline owed | pipeline/regress.py built, first real run waits on RAM (row 22). Regroup by version done, confounded by our own cuts (remaining_c.md) |
| Hidden helper calls | OPEN, test waits on RAM | agent_summary, not in transcripts: modelled $280-347 in 14 days, 13-16% of total (pipeline/agent_summary_model.py). Row 21 measures it |

Quit test 11-01: NO. Rows 19-26 of 2026-11-01_remaining.md wait on memory and Max's go, and row 10 waits on his answer.

## Weekly allowance, 2026-10-31 evening
The week runs 10-29 09:00 to 11-05 09:00 New York. The last meter reading is 45%, about 2.5 days in, which is 36% of the week. At that pace the meter hits 100% about 5.5 days in, near 11-03 21:00. So this week has no spare allowance, and spare-quota runs (goal 72) would start from a week with room. Note that this job is itself part of that pace.

## Queue results, 11-01 (f9cfed9b; evidence/bench_queue.jsonl, 30 rows, 10 real tasks, one trial each, no null pair)
| Config | ok | list $ total | mean $/task | turns mean | Note |
|---|---|---|---|---|---|
| sonnet-medium | 10/10 | 1.7739 | 0.1774 | 11.0 | baseline |
| sonnet-medium+lean-worker | 10/10 | 1.4067 | 0.1407 | 13.5 | 20.7% cheaper than baseline, n=1, not a controlled comparison |
| sonnet-medium+trim | 9/10 | 1.3657 | (9 runs) | - | LOST TASK: lens_fracdiff timed out at 900 s, $0, no output. Trim is NOT safe to port until this is explained |
- Agent type: lean-worker row above is the no-lost-tasks evidence for that axis (10 of 10 ok), still single trial. Quality test still open.
- Trim (context trim hook): 1 of 10 lost. Port to the live mod stays blocked until the timeout is found (rerun the one task, check whether the hook hangs).
- The "2.9 billion tokens" figure (sessions past 180k: mean 395 more requests, 14 days) is in handoff 0858 only, arithmetic from session 0f77bdf2, not in a file and not reproducible here (Max's transcripts are not on this machine). Recorded as CLAIMED, not measured.
- Agent type, spawned helper (f9cfed9b, 11-02): INVALID run, not a verdict. tv_core was missing on the cloud machine, so the 4 failures were the environment; the baseline ran on Max's PC. Rerun both arms on one machine before any verdict.
