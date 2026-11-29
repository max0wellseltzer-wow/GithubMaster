# Saving usage in an online session: the info dump (2026-11-02)
For a Claude Code session on a cloud machine or claude.ai/code, working in this repo. Dated lessons, not rules; DECISIONS.md and CLAUDE.md win. Compiled from the files named at the end. Nothing here was run for this note.

How to read the numbers. MEASURED: our receipts or a controlled run. SIM: a what-if over the PC's history, about 6.3% over the real bill, so under about 2% is a tie, and it prices tokens, not quality. READ: docs or other people's claims. EST: arithmetic. Most benchmark rows are one trial with no null pair. Savings overlap, so never add them. Dollars are list price. The plan meter runs about $15 per 1% of the week, so a week is about $1,500 list (MEASURED, 14 points).

## First: stop before studying tokens
The token study cost about $177 by hand class and returned $6-11 in measured live savings, Sonnet subagents aside (MEASURED, unaudited). Do not start new token research unless Max asks. Do the habits below and get on with the job. Under D202, spend on what can catch a wrong result or lost task, and never cut a check to save money.

## What is different online
- Only the repo comes with you: root and project CLAUDE.md, `.claude/settings.json`, `.claude/agents/`. The PC's `~/.claude` does not: no global CLAUDE.md, no mod (tool deferral, output cap, repeat-read memo, automatic general-purpose to lean-worker), no status line, no 180k question. So on the machines seen so far, do those by hand.
- The project settings do apply: model Sonnet (D199), subagents Sonnet medium, git instructions off, prompt suggestions off, recap off, idle and precompute compaction off, Plan and statusline-setup agents denied, attribution empty, Bash output capped at 30,000.
- Max's transcripts are not on the machine, so `tools/usage_meter.py`, `context_rent.py` and the like have nothing to read. Use the evidence files.
- Submodules may not be checked out. A missing `tv_core` made 4 of 5 helper rows fail whatever the agent did; check imports before trusting any failure. tv-core's pinned commit then was 6178b5fc; 9 of 10 task trees imported after installing it; screener_jumps also needs pynecore.
- A background job died with an idle container (5 of 10 tasks ran). Commit results as they arrive, make long jobs restartable, and do not assume a job outlives you.
- PC facts do not apply: the 3.9 GB limit, PowerShell advice, `check.bat` paths. Costs and benchmark results from the PC are not comparable with rows from a cloud machine: every arm must run on one machine.
- Not checked: whether a given online surface loads all of this, which is why a first look at `/context` is worth one call.

## Do these, largest first
1. **Stay on Sonnet (D199).** Real tasks: Sonnet medium 10/10 at $0.174 a task; Opus medium 6 of 9, $0.672 a task on the 6 passes, the other 3 failed or timed out and are logged at a false $0 (MEASURED, one trial). Main on Sonnet instead of Opus: 33.6% of the bill (25.1-46.4, SIM). Replies in real use: Sonnet $0.046-0.048, Opus $0.074-0.075, Fable $0.26-0.27 (MEASURED). Opus only when Max picks it, Fable only when he names it, Haiku only for the very simplest jobs.
2. **Hand off near 180k, before 300k, with a short note (D201).** Above 180k a reply costs about twice as much (40.1k input units against about 20k) while file changes per reply stay flat, and that band held 80% of price; treat 2x as an upper bound, since big jobs reach big contexts (MEASURED). Handing off above 150-200k: 10.1-11.9%, 3-5% against the real bill; above 500k about nothing (SIM). Never restarting: up to 54% more (SIM). Re-learning after a handoff: 10.5k tokens, $0.09 (MEASURED, n=9 against 39). A note beats a compact summary: 25k restart 10.7% against 71k (SIM).
3. **Do not restart too often.** Fresh context every 15-25 replies with heavy re-learning: -5% to -21% (SIM). One job, one chat; `/clear` between jobs.
4. **Send independent tool calls together.** One-call-after-one-call replies were up to 40% of use (MEASURED).
5. **Do not wait on background jobs inside a reply (D201).** Wake-ups were 16.8% of use, 132 M in 16 days; replies set off by background notices 340, $48 (MEASURED). Spawn together, read the results once at the end.
6. **Change model, effort, MCP, plugins and tool denies only at a chat's start.** Docs say each one rebuilds the cache (READ). One trivial reply with one flag changed, in a fresh process, cost $0.145 against $0.004, so a changed prefix is paid for again (MEASURED, one run, not itself a mid-chat test). Model changes $8.5, compaction $22.8, resume $5.3 in 14 days (MEASURED).
7. **Use helpers sparingly, and the small one.** Cost a run: general-purpose $2.28 median, Explore $1.15, lean-reader $0.49, lean-worker $0.24 (MEASURED, not controlled). First-reply context: general-purpose 44k, Explore 26k, lean-worker 11.8k, lean-reader 7.7k. Online nothing redirects general-purpose, so name lean-worker yourself unless the job needs web or nested agents. Spawned siblings share half their start, so spawn in one message. Before a fan-out, count agents x replies x context: an 84-agent session cost $204 plus $77 main.
8. **Read slices, and do not search the root.** Read results over 8k are 51% of Read tokens (MEASURED). Use Read with offset and limit, not `sed -n` (13.6% of shell result tokens). Grep `plans/PLAN_TOC.md`, then read one slice of PLAN.md, which had been read 365-485 times. Glob at the root timed out 37 of 43 on the PC; online the disk differs, but always pass a folder.
9. **WebFetch a known page before WebSearch.** A search runs a hidden request of about 14k tokens, $0.074 against $0.025 (MEASURED). Small: 23 a week is about 0.1%.
10. **Write full briefs and name the files.** Full prompts with scope and a done-criterion averaged 346k weighted against 500k for 6-20 characters; "fix it" 1.87 M (MEASURED). A brief to a helper is not the cost: median about 430 tokens.
11. **Medium effort for helpers; low is worth a look.** Opus medium against high: -33% cost on one digest job (MEASURED). Sonnet low against medium on 9 real tasks on one cloud machine: both 9/9, $1.555 against $1.818, -14.5%, one trial (bench_fair_2026-11-02.jsonl). Too thin for a default.
12. **Write scripts with the Write tool, not heredocs with backslashes.** The escape hook blocked 72-133 a week, $9-10 (MEASURED; the hook is PC-side unless project settings carry it).

## Already tried and dead: do not spend on these again
| Idea | Result |
|---|---|
| Free compaction, masking old tool results | $2,160 against about $1,085 for note and /clear (SIM) |
| Terse or "caveman" prose | about 1% at most (MEASURED) |
| A "work leanly" brief in the system prompt | +16% and +38% (MEASURED) |
| Bash output filters, RTK | 1-6% (SIM); RTK's own tracker reports +18% and a false Success (READ) |
| Capping tool results at 2k or 5k | +2.5-2.9%, +0.7-1.3% (SIM), and lost detail |
| Moving big results into subagents | about 0 (SIM) |
| Read size cap | saves 2%, costs 2% in retries (MEASURED) |
| Re-read guard | 0.28 M of 4.56 M Read characters (MEASURED); repeat reads 0.9% (SIM) |
| Edit over Write, rewrite nudge | 3.6%, about $0.9; 8 of 1,767 Writes kept 70%+ of lines (MEASURED) |
| Path hints by file name | 1.9% hit (MEASURED) |
| Code graphs, repo maps, LSP | LSP +6% to +118% against grep (READ) |
| Concurrency cap 1 | refuses agents, 1 of 3 lost (MEASURED) |
| Damping line for subagents | 0 spawns in 16 runs, $3.20 against $3.02 (MEASURED) |
| omitClaudeMd on lean-worker | at most $0.73 in 14 days, and hides the Never list (arithmetic) |
| Dropping CLAUDE.md | commit test 3/3 both ways, -9% on one trivial commit (MEASURED, thin; real-task arms still owed); the whole file is at most $2.84 in 14 days (arithmetic) |
| Fancy prompt styles for judging | no arm beat plain, 528 calls, most used 1.5-4x the output (MEASURED) |
| Start-up flags from the docs | 0 tokens each, but setting one re-writes the cache (MEASURED) |
| Hooks as a lever | all standing machinery about 2.3% of a week (MEASURED) |
| Token Economizer | its stuck check about $1.91 in 14 days; the rest is tool pruning already done (READ, arithmetic) |
| Compact summary length | flip test 19 of 20 against 16 of 20 with full context, $3.28, not separable from noise (MEASURED, n=20) |

## Open leads, none proven
- **Hidden agent_summary calls (largest).** Issue 86879: a background Agent helper gets a summary call about every 30 s when its transcript changed, not shown in transcripts. Modelled by that method on the PC's 14 days: 5,382 calls, $280-347, 13-16% of total. A model, assuming every helper was background with the feature on. Until proven: fewer and shorter background helpers. Test: `pipeline/row21.sh` or `b24_summaries.py`, which needs a real interactive session. The only known switch, `CLAUDE_CODE_FORK_SUBAGENT=0`, is undocumented and disputed; do not set it unproven.
- **Lean-worker as a spawned helper.** Mixed and thin. Against general-purpose on the PC: 4 of 5, $0.551 against $0.733 on the 4 shared passes, n=1. Against doing the job in the main chat on a cloud machine: 6/6, $0.973 against $0.951 on 6 tasks, one trial. So a helper is not itself a saving; use one for isolation or parallel work.
- **Sonnet low first, run the tests, step up on failure.** Haiku then Sonnet priced at $0.978 against $1.774, assuming a perfect free check; Haiku passed 5 of 10 real tasks. Not a default: a lost task is what Max ruled out.
- **Naming the touched files in the request:** about -15% (EST, untested). **One-shot with files and test in the prompt, no tools:** about $0.048 against $0.174 (EST, untested).
- **Unfinished on the PC:** regression baseline, replication with a null pair, config variants, check_all (`brain/ideas/2026-11-01_remaining.md`).

## Measuring, if you must
- Writes are the big bill: 45%, reads 24.5%, visible output 17.3%, thinking 13.1% (MEASURED). Cache reads cost 0.05x input on Opus and Sonnet 5.5.
- Dollars at list price predict the weekly limit; token counts do not (best fit 2.2x off).
- Count one response once: transcripts log it per content block, and a first count of cache collapses came out at $283 against a real $37.
- Prove a verifier on a known-good solution first: two were wrong. Read `modelUsage` in every receipt. Run every arm on one machine, with a null pair if you will claim a gap.
- A timed-out row reports a false $0.
- Thinking signatures are 22.4 M characters of base64 in transcripts: leave them out of any count.

## Where this comes from
`brain/ideas/2026-11-02_long-session-best.md` (every tested way, by scenario; start here for more). `brain/savings/2026-11-02_context-rent.md`, `2026-11-02_online-layouts.md`. `brain/ideas/2026-11-01_token-board.md`, `2026-10-31_axis-ledger.md`, `2026-11-01_remaining.md`. `brain/library/lean-study/evidence/remaining_a.md`, `_b.md`, `_c.md`, `bench_fair_2026-11-02.jsonl`, `bench_real_quiet.jsonl`, `flags_2026-11-02.txt`. Numbers audited 11-02 by numbers-auditor against these; 3 corrected.
