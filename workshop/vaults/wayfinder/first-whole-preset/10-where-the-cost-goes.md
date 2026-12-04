type: research
status: open
blocked-by: 06

## Question

Where does the cost of Max's real sessions go, and which setting, hook or piece takes the most of it away?

## Method, 2026-11-23

Every transcript in `~/.claude/projects` (1,680 files, 2026-10-04 to 2026-11-23) walked into one table: each
request, and everything that entered its context since the request before. No session started, no token spent.
Cost is in units, a token weighed by its list-price multiplier: input 1; cache read 0.05 on opus-5-5 and
sonnet-5-5, 0.025 on fable-5-1 and 5-2, 0.1 elsewhere; 5-minute cache write 1.25; 1-hour write 2; output 5
(platform.claude.com pricing and prompt-caching pages, read by a subagent on this date). A plan is not billed
at list price, so units rank costs; they are not a bill. The experiment code gave back 11 planted answers on a
made-up table before it was run on the real one. Scripts and result files: `scratch/replay/` beside this ticket.

## Found

| # | finding | how known |
|---|---|---|
| 1 | Cache reads are 47.6% of cost, cache writes 35.0%, output 17.4%. Subagents are 27.0%. By tokens cache reads are 97.3% (ticket 06), so token counts overstate them. | measured |
| 2 | 294 times a main session was picked up after an hour or more, found no cache, and wrote 91,760,705 tokens again: 10.4% of all cost. In the last 14 days: 100 returns, 25.5% of that period's cost. | measured |
| 3 | Why: `~/.claude/settings.json` has `autoCompactEnabled: false` and `idleCompaction: false`, and `C:/Autotrade` sets `idleCompaction: false`. Idle compaction is on by default and shrinks a conversation of 200,000 tokens or more about an hour after its last request (code.claude.com settings reference, read by a subagent). No compaction in the transcripts is marked as idle. | read on this PC and in the docs |
| 4 | A small window thrashes. 207 compactions fired under 200,000 tokens (median 118,033 before, 74,114 after) and came 21.5 requests apart; in the two large projects they ran in (`C--Users-Max`, `C--Autotrade`), the rewrite after compaction was 21.5% and 14.5% of cost. The 51 that fired above 200,000 (median 617,776 before, 80,971 after) came 220 requests apart. | measured |
| 5 | Where to fire. Measured on the real compactions: a summary is 5,358 tokens (median of 265); 56.5% of the next prompt is written again; 1.91 files read before it are read again (2,936 tokens); with the window at 150,000, 203 automatic compactions fired at a median of 118,064, so about 32,000 under the window. The main sessions replayed with those values and an idle cut at 100,000: firing at 100,000 saves 21.3% of all cost, 140,000 31.5%, 200,000 32.6%, 225,000 33.2%, 250,000 33.0%, 275,000 32.5%, 300,000 31.9%, 400,000 29.5%. Across six views (all sessions, the last 14 days, opus-5-5 alone, fable-5-2 alone, files read again counted at nothing and at three times) firing at 250,000 is never more than 1.1 points under the best and 275,000 never more than 1.0; 200,000 is up to 7.6 under (fable-5-2), 160,000 up to 10.9. An idle cut alone saves 22.1%. Main-session cost in the last 14 days: 58.2% fable-5-2, 31.2% opus-5-5. A first pass with assumed values (a 23,400-token summary, the whole prompt written again) had put the best point at 200,000. | simulated on measured values |
| 6 | Tool output is 2.45 bytes per token (2.40 to 2.52 by model). Thinking tokens stay in the context (0.99 per token, as the extended-thinking page says for these models). 252 tokens per request arrive that nothing below explains. Least squares on 56,945 request pairs, 4,072 dropped as outliers, R squared 0.9914; output came out at 0.96 per token, which checks the fit. | fitted |
| 7 | What a prompt grows from: tool results 47.8%, visible output 18.2%, thinking 13.3%, the unexplained constant 8.8%, user text 1.8%, hook text 0.2%. | fitted |
| 8 | What rides along, as a share of all prompt tokens read: Bash results 14.7%, Read results 8.3%, the skill listing 7.3% (5.6% at the rate the app reported for one session), user text 4.3%, PowerShell results 1.9%, SessionStart hook text 0.6%. Per-prompt hook text is small: the largest is 5,360,263 byte-turns against the skill listing's 3,002,292,151. | fitted |
| 9 | trim.pointer as installed saves 1.8% of all cost. 2 of its 20 real cuts were read back later; at that rate the net is 1.45%, and it stops paying only if 49.7% are read back. Head and tail of 20 lines in place of 40 would save 2.7%; a limit of 2,000 with them 3.5%. How often a shorter cut is read back is not known, so nothing was changed. | measured, small sample for read-back |
| 10 | A 1-hour cache for subagents would cost 5.2% more, not less: 117,216,693 units added to every write against 27,806,548 saved on idle misses. | measured |
| 11 | general-purpose subagents on opus-5-5 were 14.1% of all cost and are 0 in the last 14 days. Model switches lost 1.0% (40 of them), an effort change 0.1%, a ToolSearch result 0.2%. | measured |
| 12 | Half the reads are of a whole file (4,448 of 8,873); 23.9% of all read bytes lie above 20,000 bytes in a read (974 reads). | measured |
| 13 | arXiv 2607.12161 is "Token Reduction Is Not Cost Reduction" (Weinberger, Hozez). Its Table 1 gives the harness base 74.7% of cost, as `tools.lean` says. It reports a filter that cut tool-output tokens 38.4% while the bill rose 6.8%. The words `trim_pointer.py` credits to it (cut redundant retrieval, keep dense evidence) were not found in the part that was read (about 80,000 of 196,000 characters). | read by a subagent |
| 14 | Live, 2026-11-23, one headless opus session with Max's user settings loaded (both switches off) and a folder holding `compact.window`: it compacted by itself once, at 271,080 tokens under a window of 300,000, to 21,225. It then listed 60 of 60 codes it had been told to keep, 39 of 39 from the files read before the compaction. 62 turns, 539 s, $5.18 at list price. The control, the same task with no piece: no compaction, the prompt grew to 404,385, 60 of 60 codes, 61 turns, 629 s, $5.94. With the piece 12.9% cheaper and 40.6% fewer cache-read tokens, one run each. Two earlier runs never reached the window, by the test's own fault: a user-level hook cut each Read near 17,000 bytes and blocked reading a file again. | seen live, one run |

## Built from it

- `compact.window` (kits/remember/compact), in lean-long: turns compaction and idle compaction on for the repo, window 300,000, idle floor 100,000. Automatic compaction seen live (row 14); idle compaction not. By the installed CLI's code (read 2026-11-24, CLI 2.1.331) it arms only in an attended session whose last request wrote a 1-hour cache, fires about 54 minutes after it, and is refused when the cache already lapsed (the timer is over 60 s late: a sleeping computer), when the context is under the floor (at least 100,000), when the prefix changed, and when the plan's limit status is not 'allowed' (near the limit). Headless `-p` never arms it. The threshold is min(window - 33,000, (window - 20,000) x CLAUDE_AUTOCOMPACT_PCT_OVERRIDE): 257,600 at a window of 300,000 on this host, which sets 92, and 267,000 with no override; 67,000 at 100,000 either way (seen live 2026-11-28, CLI 2.1.332, the stream's autocompact_state event, six runs; see [what a compaction costs](23-what-a-compaction-costs.md)); the 271,080 of row 14 was the conversation's size when it fired, not the threshold (the check runs between requests, so one step can carry a conversation past it: inferred, not checked). See [what a compaction costs](23-what-a-compaction-costs.md).
- trim.pointer covers PowerShell; reads.once cut (ticket 06). Row 9's trim.pointer figures were measured on the 40+40-line code; the trim package (branch ghm/trim, commit 27ab44e, merged in 7451d8c on 2026-11-28) changes it to a byte budget, so they describe that older code, not the new one. On the new code, 3 rounds on haiku of trim-exam.toml (exp 20261128-153952-s28, usage.txt on branch ghm/run-proofs, lines 3458-3463): Bash calls lean-long 3/3/3 against lean-long without trim.pointer 4/3/3, all 6 right, $0.0155 against $0.0151 at list price. A range, and no difference worth having: lean-long's BASH_MAX_OUTPUT_LENGTH=12000 cut the output before any hook saw it.

## Re-seen 2026-11-28: a cold return staged in 7 minutes (finding 2)

Finding 2 is the cost of a return after the cache lapsed. The RUNS package staged it on haiku (CLI 2.1.332): a
conversation of about 100,000 tokens, CLAUDE_CODE_PROMPT_CACHE_TTL=5m, 400 s idle, 3 seeds per way, list price.
Rows: workshop/bench/usage.txt on branch ghm/run-idle, lines 3458-3577 (t 14:37-15:11), and the last 16 lines of
exams.txt there. Plan usage was not read (every row: plan_void "null meter").

| way after the gap | first request after the gap: written to cache (plain input) | whole run | recall /15 |
|---|---|---|---|
| stay (no cut) | 100,179 cold; 71,883 and 72,294 with the 28,216-token prefix warm | $0.06-0.08 | 15, 15, 14 |
| `/compact` | 1,913 (71,329 / 72,031 / 71,692 plain input) | $0.06 | 15, 14, 15 |
| session-written handoff note, then /clear | 36,662 cold; 8,448 and 8,453 warm | $0.03 | 15, 15, 15 |
| note written by code, then /clear | 36,667 cold; 8,452 and 8,446 warm | $0.02-0.03 | 12, 14, 13 |

Three seeds are a range, not a measure. The seeds ran side by side, so only seed 1 started fully cold. A
compaction after the gap does not save the cold cost: it sends the history as plain input instead.

## Next, best first

1. Max's own settings file still has both switches off; only he changes it. It governs every folder no piece is installed in (`C--Users-Max` lost the most to idle returns).
2. See idle compaction live: an interactive session of 100,000 tokens or more on a 1-hour cache, left about 54 minutes with the switches on and the plan not near its limit. It needs the computer awake at that minute; the app keeps it awake only while a session works.
3. Many real runs, not one: the live task of row 14 and the long task, at windows 200,000, 300,000 and 400,000 and with no compaction, several runs each, read on the plan's usage meter and on what the session recalls afterwards.
4. The skill listing by plugin: which plugins to switch off (`plugins.lean` names three).
5. trim.pointer with 20 lines of head and tail: how often the cut is read back.
6. Effort level as an arm: thinking is 13.3% of what a prompt grows from.
7. Whether the walk becomes a GithubMaster tool (`replayGHM`), so the ledger can be rerun each month: Max's call.
   Until then it is the scripts in `scratch/replay/`.
