# Usage atlas (2026-10-31, session b8d0643a)

Max asked for "multitudes of fascinating and helpful information regarding our usage", backed by "huge" web research.
Full report, private page: https://claude.ai/artifact/Qp5j3H8uCxCSfAqTUNWWyo

## What changes what we believed
- "Cache reads are the main drain" (token-cuts baseline) is out of date. This week at list price: reads 16%, cache writes
  47%, output 37%. Opus 5.5 reads cost 0.05x input; usage_meter assumes 0.1x. Over 16 days at meter weights: 63/25/12.
- The 16-day baseline mixes two eras. 10-16..22 averaged 75.6 M a day, 10-25..30 averaged 22.5 M. Compare from 10-25.
- Largest lever now: effort. Opus default is xhigh: 3,001 output a reply against 709 at high since 10-29, about 17% of
  cost in that window. Anthropic's benchmark: high 95.3% solved at $0.29, xhigh 96.7% at $0.74. Max decides.
- Token life price on Opus 5.5 (input-price units): 2 + 0.05n in, 7 + 0.05n out. Rent passes the write only at n = 40.
- Thinking stays in context (test on 175 replies), so it pays output, write and rent.
- A token here is about 2.2 to 2.9 characters, not 4.
- Four weekly walls in four weeks, 114.3 h locked out. "165 M a week" in the token note is too low: full weeks ran
  201 M to 548 M.

## The limit question stays open
Token counts on this PC do not predict the weekly limit: no weighting tried comes closer than 2.2x across the known weeks
(`fit.txt`). "Cache reads don't count" fit the last two full weeks within 5%, then failed on the week to 10-15. Cloud
sessions and claude.ai share the limit and are invisible here.
To settle it: `~/.claude/statusline.py` now appends to `~/.claude/mods-data/limit_log.jsonl` each time a plan percentage
moves (0 model tokens; backup `statusline.py.bak-limitlog-2026-10-31`). `python tools/limit_fit.py` compares them with
the transcripts. Rerun it about 2026-11-07.

## Max's rulings (2026-10-31, after the atlas)
1. Opus default effort: high (`modelSettings.claude-opus-5-5.effortLevel`, was xhigh). Hard turns: `/effort xhigh` or "ultrathink".
2. Subagents: Sonnet at high effort (`CLAUDE_CODE_SUBAGENT_MODEL=sonnet`, `CLAUDE_CODE_SUBAGENT_EFFORT=high` in the user
   settings env; the effort variable takes effect from v2.1.316). An agent file or spawn that names a model still wins.
3. Auto-compact stays off. Compact or hand off by hand before leaving a big session idle over an hour.
Applied to `~/.claude/settings.json`; backup `settings.json.bak-effort-2026-10-31`. New sessions pick them up.

## Built on Max's "get it done" (2026-10-31, same session)
- Rules added to the global CLAUDE.md Tokens section: batching sharpened, no root Glob (use plans/PLAN_TOC.md), Fable only
  when named. Helpers off in settings: terminal title (and its title request), away summaries, goal check-ins, idle
  compaction (backup `settings.json.bak-helpers-2026-10-31`).
- Statusline: rent per reply, cold-return dollars from 150k, calls/reply over the last 20 replies, FABLE flag. Tested on a
  sample: `rent 7.6¢ | cold $6.04 | FABLE 2.5x`.
- `tools/plan_toc.py` -> `plans/PLAN_TOC.md` (44 sections). `tools/cache_keepalive.py` (selftest passed; mechanism tested:
  a resumed ping read 88% from cache). Lessons: `brain/savings/2026-10-31_usage-atlas-lessons.md`.
- Terminal mod (`~/.claude/mods/max-buttons`): tight cap one notch looser (200 lines, 10k chars, 40 at each end; auto-tight
  from 150k). `claude plugin test .`: 82 pass, 0 fail.
- Tested and closed: sibling subagents already share half their birth (5,351 read of ~11k); the stagger idea has nothing left.
- Not testable from inside a session: `/btw`, plan-mode cost comparison. Max can try `/btw` once.

## Open
- Glob at the workspace root: 50 of 137 calls timed out. Not caused by .gitignore alone: `CLAUDE_CODE_GLOB_NO_IGNORE=false`
  still timed out. `data/` holds 690,909 files. Cause unknown; passing a subfolder works.
- usage_meter counts output from the first streamed line (about 5.5% low on older replies) and uses 0.1x reads for every
  model. Left alone so the baseline stays comparable.
- Auto-compact went off on the PC at 01:05 on 10-31. Left as it is. The page has a break-even card for compacting by hand.

## Files, in `2026-10-31_usage-atlas/`
`research_1..5_*.md`: the web research with URLs (Anthropic docs, agent builders, papers, community tools, ideas from other
fields). `deep_audit.py`, `pass2.py`, `pass3.py`, `render.py`: the transcript audit, first lines say how to run them. One
run takes about 6 minutes and most of the free RAM. `fit.txt`: the limit evidence. `usage_atlas.html`: the page's source;
to change the page, edit this file and publish it with `url` set to the page above.
