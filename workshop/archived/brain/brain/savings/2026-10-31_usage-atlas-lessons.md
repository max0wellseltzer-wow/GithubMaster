# Lessons from the usage atlas (2026-10-31, session b8d0643a)

Measured on 16 days of this PC's transcripts (25,066 replies, 788 M weighted) and tested where it says tested. A lesson
here is not a rule. Full report: brain/ideas/2026-10-31_usage-atlas.md and its folder.

- Reply count is the lever, not reply size. 12,762 replies were one tool call after one tool call: up to 40% of use.
  Every reply re-reads the context (0.05x on Opus 5.5) and thinks first. The statusline now shows calls/reply over the
  last 20 replies; green from 1.6.
- Wake-ups from background tasks cost 132 M in 16 days (16.8%). Spawn parallel agents in one message, give them a file
  to write, read it once at the end. Never wait on a job inside a reply when the next step needs nothing from it.
- Replies after an error: 5.4%. Known causes: Glob at the workspace root (50 of 137 timed out; a subfolder works), hook
  blocks, "read before edit", PowerShell multi-op refusals (tool now off).
- Tested: lean-worker siblings spawned in one message each read 5,351 and wrote 5,718 at birth, identical. Half the birth
  is already shared through the common system prompt; the per-spawn half cannot be. General-purpose births were 32k, 0 read.
- Tested: `claude -p --resume <id> ping` re-read 12,373 of 14,057 tokens from a 20-second-old cache and wrote 1,716. A
  ping every 50 minutes keeps a parked session warm for about 0.05C each against 2C on a cold return. Tool:
  `tools/cache_keepalive.py` (Max starts it; pings count as replies on the plan).
- The output cap's go-backs: 15 of 29 cut outputs were opened again this week, each a round trip. Tight mode was opened
  every time it cut. Notch loosened on 2026-10-31 (tight 100->200 lines, 5k->10k chars; auto-tight from 150k instead of
  100k). Check cap_stats.json in a week: if opens stay under a third of cuts, the notch is right.
- Prompts of 6-20 characters averaged 500k weighted; 2k-10k briefs averaged 346k with fewer replies. "fix it" cost 1.87 M
  a time. Scope, done-criterion and what not to do in the prompt is the cheapest token Max can spend.
- Thinking stays in context after the reply (175-reply test), so an effort level pays three times: output, cache write,
  rent. Opus default is now high; xhigh on demand.
- Prices: Opus 5.5 reads are 0.05x input; usage_meter weighs 0.1x. A token here is about 2.2-2.9 characters, not 4.
- Token counts on this PC do not predict the weekly limit (best weighting still 2.2x off across four walls). The
  statusline logs every percentage move to ~/.claude/mods-data/limit_log.jsonl; `tools/limit_fit.py` reads it.
- Helpers switched off 2026-10-31 (settings): terminal title and its Haiku title request, away summaries, goal check-ins,
  idle compaction. Revert: remove CLAUDE_CODE_DISABLE_TERMINAL_TITLE and CLAUDE_CODE_GOAL_CHECKIN_MINUTES from env, set
  awaySummaryEnabled and idleCompaction true. Cost: sessions no longer get auto-titles in /resume.
- plans/PLAN.md was read 485 times (683k tokens). `tools/plan_toc.py` writes plans/PLAN_TOC.md (44 sections with line
  ranges): Grep the index, Read one slice.
- Not worth doing, per the research: terse "caveman" prompts (output prose is 3-5% here), RTK-style output filters
  (-5% to +1% in 1,740 runs), memory or cache proxies (unsafe or unmeasured), cutting CLAUDE.md further.
