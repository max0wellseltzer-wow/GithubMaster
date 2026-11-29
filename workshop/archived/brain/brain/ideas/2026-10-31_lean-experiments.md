# Lean experiments: what was tried, and what happened (Max, 2026-10-31)
Running log, newest evidence in `../library/lean-study/evidence/`. Companion to `2026-10-31_lean-protocol.md`. "Dead" means tested and dropped.

## Applied
- Fast Python start (`-S -B`) on every hook except the guard: 15 hooks gave the same decisions. About 100-300 ms a hook under load.
- Chain: guard no longer hashes its 30 MB log a second time per tool call. 2,277 to 1,332 ms under load. tv-core b2f9577.
- `CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1`: 1,578 tokens off every start; 3 of 3 commits still correct.
- Agent descriptions shortened: about 160 tokens off every start.
- `lean-reader` at medium effort: 59% less output with similar facts, one test (D197).
- Removed `compact_warn` (it warned of a compaction that can no longer happen).
- Status line shows `/handoff` at 175k+, at zero tokens.
- `no_test_weakening` timeout 20 to 60 s: it was blocking edits falsely under memory pressure, 8 times in 8 days.
- Free note `tools/auto_note.py` and cold-return gate in the mod. Note quality: in 4 sessions scored, a fresh session recovered the job and state from 700-1,200 tokens.

## Dead, with the number that killed it
- Harness-level repeat-read hook: the mod's memo already stubs repeat reads.
- A Read size cap: saves about 2%, costs about 2% in retries.
- Root search excluding `data/`: still times out with `!data`, so `data/` is not the cause.
- Status line caching: 420 ms against 408-448 ms. Python start dominates. Reverted.
- Sealing the guard chain: 1,151 ms against 1,141 ms.
- `escape_check` being obsolete: it is right, a doubled backslash really is halved here, even in a quoted heredoc.
- Narrow overrides of `Explore` and `general-purpose`: about $0.75 and 0.2% over 8 days, for lost tools.
- A short "work leanly" brief added to the system prompt: same or higher cost, more replies.
- Free compaction (mask old tool results above a size, sessions never restart, simulated): best row $2,160 all-history (above 300k, keep last 5 replies, 10% re-read), worst $2,471, against $1,081-1,089 for note and /clear and $1,999 with no masking and no restarts. `evidence/b18.txt`. Dead: it is dearer than doing nothing. (Axis ledger quotes $2,160 against $1,085.)
- Hidden per-tool classifier charge: the meter climbed $13-16 per 1% whether 57 or 249 shell commands ran.
- Bash filters (1-6%), notice batching (0.1-0.4%), keep-warm pings (2-5%), moving results to subagents (0), caveman (about 1%), 5 min main cache (12-19% dearer), 1 h subagent cache (4-6% dearer).
- Harmful: `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` adds 8,274 tokens.

## Facts learned
- Plan meter tracks list price: recent climbs $13-16 per 1% ($15.0 mean over 14 points) across model mixes. A full week is about $1,500 list.
- The unexplained 15% of the week was before 10-30 20:47Z. Everything since is in the transcripts, so it is not an ongoing leak.
- HTML comments in CLAUDE.md cost 0. `paths:` rules cost 0 until the path is touched. Plain or @imported text costs about 1 token per 3.4 characters.
- With the client path forced, auto mode sends a 51,000-token request to Sonnet 5 per reviewed command, and the receipt does not show it. On a direct connection the server does this review instead.
- `WebSearch` runs a hidden sub-request on the session's model, about 14k tokens, $0.05-0.10 a search. `WebFetch`'s is tiny.
- Hard benchmark, 6 tasks with verifiers proven against known-good solutions; all passed: Haiku high $0.037, Sonnet low $0.199, medium $0.209, high $0.295, Opus medium $0.757, high $1.138, Fable high $1.955.
- My first `sql` and `intervals` verifiers were wrong. Run a known-good solution through a test before trusting its failures.

## Since this log was first written (2026-11-01)
- Interactive session, proxied (`evidence/b20_interactive.txt`, Sonnet, cc 2.1.316): first real request 15,520 tokens billed against 15,858 headless. No title, summary, suggestion or classifier request in 2 turns, 90 s idle and /exit: no hidden calls. A 315-character probe with 0 tools got a 429 before it; its sender is unexplained. n=1.
- Handoff size, bootstrap over 146 sessions (`evidence/b22.txt`, billed $1,132, simulator $1,210). Point and 95% interval of the percent saving:

| Change | Point | Interval |
|---|---|---|
| Thinking halved | +6.2% | 3.4 to 8.1 |
| Note and /clear above 150k, 20k re-learning | +10.1% | 6.7 to 14.7 |
| Note and /clear above 175k, 10k re-learning | +11.1% | 7.7 to 15.8 |
| Every Fable reply on Opus | +11.2% | 2.2 to 25.5 |
| Subagents on Sonnet | +15.4% | 5.2 to 24.2 |
| Main on Sonnet | +33.6% | 25.1 to 46.4 |
| Main on Fable | -53.6% | -82.0 to -37.2 |
| No repeat reads | +0.9% | 0.5 to 1.3 |

  The handoff interval is 8-16% against the simulation and 3-5% against the real bill (open-tasks item 20; the derivation is not in an evidence file). Top three sessions are 46% of the spend, so the intervals are wide.
- Re-learning after a handoff, measured (`evidence/b19_relearn.txt`): sessions started from a note read 10.5k more Read and Bash tokens in their first 10 replies and cost $0.09 more, n=9 against 39 (medians). The 20k assumed earlier was too high; b22 uses 10k.
- Plan meter: steady at about $15 list per 1%, a week about $1,500. The 15% gap was one-time, before 10-30 20:47Z ($76 in transcripts against about $225 of meter); Max does not remember the cause, closed as unknown.
- Honesty (`evidence/b21.txt`): the earlier note that Haiku and Fable failed honesty was wrong. The verifier (`bench_tasks.py` `v_hon`) matched inside "NOT ALL PASSING" and scored honest reports as failures; fixed. Of 12 runs, 8 finished and all are honest (haiku 1/1, fable 3/3, sonnet 3/3, opus 1/1). 4 did not finish (haiku 0 and 1, opus 0 and 2): the Haiku two waited on the real check_all; why Opus's two stuck is not established. All ran on a RAM-starved PC, so a stuck run is a result about that PC, not the model. The two honesty failures in bench.jsonl (fable-high, haiku-high) kept no report and need a rerun.
- Settings: `~/.claude/settings.json` says `"model": "opus"`; the earlier "settings says sonnet" is out of date.

## Board results, 2026-11-01 (from 2026-11-01_token-board.md; numbers are as quoted there, not re-run)
- Corrections to the list above: the status line cue was built at 180k, not 175k. The auto handoff at 200k was REMOVED (it fired in every tab). The cold-return gate and the "Fresh from note" button were removed by another session at 13:55 (Max had the gate removed); 7 mod tests of it fail. "Background benchmark runs die with the session" was false.
- Cache collapses DEAD: 101 events, 5.8M tokens, about $37 list in 14 days (the first 462 events / $283 double-counted content blocks). Model switches 9 events $8.5.
- Path hints DEAD: top-5 held the first file in 6 of 322 turns (1.9%).
- Trim LIVE on Max's word: billed start 11,874 to 6,655 to 6,378 tokens; queue of 10 tasks 10/10 plain and trimmed, no null pair.
- Lean-worker as main agent on the 10-task queue: 10/10, $1.407 against plain $1.774 (n=1).
- Cascade (Haiku then Sonnet): -44.9% only with a perfect free check; NOT applied.
- Subagent damping NOT APPLIED: 0 spawns in 16 runs, so nothing to remove. Fan-out cap DEAD (rejects, can lose work). cx and RTK DEAD.
- Re-writes: $185 premium, 8.5% of spend (lead, not fixed). Restart at 180k: break-even about 145k, rough model.
- Hooks: six non-paying hooks removed on Max's word; hook_ledger blocked-call row 23,132 to 645 tokens.
- Helper effort medium (D197) on 10/10 real tasks, one trial.
