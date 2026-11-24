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
made-up table before it was run on the real one. The scripts and result files are not in the repo: the layout has
no folder for them (Next, 7).

## Found

| # | finding | how known |
|---|---|---|
| 1 | Cache reads are 47.6% of cost, cache writes 35.0%, output 17.4%. Subagents are 27.0%. By tokens cache reads are 97.3% (ticket 06), so token counts overstate them. | measured |
| 2 | 294 times a main session was picked up after an hour or more, found no cache, and wrote 91,760,705 tokens again: 10.4% of all cost. In the last 14 days: 100 returns, 25.5% of that period's cost. | measured |
| 3 | Why: `~/.claude/settings.json` has `autoCompactEnabled: false` and `idleCompaction: false`, and `C:/Autotrade` sets `idleCompaction: false`. Idle compaction is on by default and shrinks a conversation of 200,000 tokens or more about an hour after its last request (code.claude.com settings reference, read by a subagent). No compaction in the transcripts is marked as idle. | read on this PC and in the docs |
| 4 | A small window thrashes. 207 compactions fired under 200,000 tokens (median 118,033 before, 74,114 after) and came 21.5 requests apart; in the two large projects they ran in (`C--Users-Max`, `C--Autotrade`), the rewrite after compaction was 21.5% and 14.5% of cost. The 51 that fired above 200,000 (median 617,776 before, 80,971 after) came 220 requests apart. | measured |
| 5 | Replayed on the main sessions, with a compaction priced as a cached read plus about 23,400 output tokens plus a 72,200-token rewrite: a window of 100,000 saves 13.3% of all cost, 150,000 29.9%, 200,000 31.0%, 300,000 27.6%, 500,000 18.0%. An idle cut alone saves 20.8% (at 200,000) or 22.1% (at 100,000). Window 200,000 with the idle cut at 100,000: 32.4%. What a summary loses, and the work redone because of it, is not priced. | simulated |
| 6 | Tool output is 2.45 bytes per token (2.40 to 2.52 by model). Thinking tokens stay in the context (0.99 per token, as the extended-thinking page says for these models). 252 tokens per request arrive that nothing below explains. Least squares on 56,945 request pairs, 4,072 dropped as outliers, R squared 0.9914; output came out at 0.96 per token, which checks the fit. | fitted |
| 7 | What a prompt grows from: tool results 47.8%, visible output 18.2%, thinking 13.3%, the unexplained constant 8.8%, user text 1.8%, hook text 0.2%. | fitted |
| 8 | What rides along, as a share of all prompt tokens read: Bash results 14.7%, Read results 8.3%, the skill listing 7.3% (5.6% at the rate the app reported for one session), user text 4.3%, PowerShell results 1.9%, SessionStart hook text 0.6%. Per-prompt hook text is small: the largest is 5,360,263 byte-turns against the skill listing's 3,002,292,151. | fitted |
| 9 | trim.pointer as installed saves 1.8% of all cost. 2 of its 20 real cuts were read back later; at that rate the net is 1.45%, and it stops paying only if 49.7% are read back. Head and tail of 20 lines in place of 40 would save 2.7%; a limit of 2,000 with them 3.5%. How often a shorter cut is read back is not known, so nothing was changed. | measured, small sample for read-back |
| 10 | A 1-hour cache for subagents would cost 5.2% more, not less: 117,216,693 units added to every write against 27,806,548 saved on idle misses. | measured |
| 11 | general-purpose subagents on opus-5-5 were 14.1% of all cost and are 0 in the last 14 days. Model switches lost 1.0% (40 of them), an effort change 0.1%, a ToolSearch result 0.2%. | measured |
| 12 | Half the reads are of a whole file (4,448 of 8,873); 23.9% of all read bytes lie above 20,000 bytes in a read (974 reads). | measured |
| 13 | arXiv 2607.12161 is "Token Reduction Is Not Cost Reduction" (Weinberger, Hozez). Its Table 1 gives the harness base 74.7% of cost, as `tools.lean` says. It reports a filter that cut tool-output tokens 38.4% while the bill rose 6.8%. The words `trim_pointer.py` credits to it (cut redundant retrieval, keep dense evidence) were not found in the part that was read (about 80,000 of 196,000 characters). | read by a subagent |

## Built from it

- `compact.window` (kits/compact), in lean-long: turns compaction and idle compaction on for the repo, window 200,000, idle floor 100,000. Not seen live.
- trim.pointer covers PowerShell; reads.once cut (ticket 06).

## Next, best first

1. Max's own settings file still has both switches off; only he changes it. It governs every folder no piece is installed in (`C--Users-Max` lost the most to idle returns).
2. See it live: that a repo's keys win over the user's, and that idle compaction fires. It needs the computer awake; the app keeps it awake only while a session works.
3. An arm: lean-long at windows 150,000, 200,000 and 300,000 on the long task, cost and correctness, to put a real run beside row 5.
4. The skill listing by plugin: which plugins to switch off (`plugins.lean` names three).
5. trim.pointer with 20 lines of head and tail: how often the cut is read back.
6. Effort level as an arm: thinking is 13.3% of what a prompt grows from.
7. Where the walk and its experiments live. The layout guard refused a new dated folder under the research folder;
   they are in the scratchpad of the session that ran them, which a reboot can clear. A folder for them, or the walk as a
   GithubMaster tool (`replayGHM`) so the ledger can be rerun each month: Max's call.
