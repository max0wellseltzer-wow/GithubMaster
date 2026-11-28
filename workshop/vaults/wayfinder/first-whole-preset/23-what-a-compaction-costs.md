type: research
status: open
blocked-by: none

## Question

What does a compaction cost, and what sets the prompt cache's lifetime (TTL) that decides whether it is cheap?
This answers Max's Q2 (his prompt 12, as research note r06 quotes it: "does autocompaction cost claude usage when it happens? If so only write
the handoff."). Opening or closing this page is Max's.

Marks: seen live / measured / read (in the docs or the binary) / not checked, each with date and CLI version.
The CLI that runs is the ELF `/opt/claude-code/bin/claude`; the npm `cli.js` under /opt/node22 is a stale 2.1.42.

## Answer to Q2: yes, a compaction costs usage

- Seen live 2026-11-28, CLI 2.1.332, haiku, one run, a throwaway git folder with no pieces, window 300,000:
  one turn that read a file, then `/compact` as a second stdin message. The compaction was one request:
  2,031 input, 779 output, 34,482 cache read, 112 cache write (5-minute bucket), $0.00095 at list price
  (total_cost_usd 0.00733 before, 0.00828 after; it does not restart at /compact). It shrank the
  conversation from 34,634 to 4,555 tokens in 3,830 ms. num_turns 0: no model turn is counted, but tokens are.
  Seen again 2026-11-28, CLI 2.1.332, haiku, a second throwaway folder (the verify run of this page): 45,080 to
  4,882 tokens in 6,777 ms, 3,853 input, 1,435 output, 42,759 cache read, 458 cache write (5-minute bucket),
  $0.00159 at list price (total_cost_usd 0.00525 before, 0.00683 after), num_turns 0. Two runs: a lead, not a range.
- Seen live 2026-11-24, CLI 2.1.331 (research note r06, F11): the same on a 35,635-token conversation: 35.6K
  read from cache, 2,206 input, 917 output, on the main model, not the subagent model.
- Read (docs, prompt-caching and costs pages, 2026-11-24): with the cache warm the summary request reads the
  history at cache-read price; with it cold (a return after the TTL) the whole history is input again and is
  written again. "/compact costs the most when you resume an old session"; "/clear costs nothing".
  Cold cost on this host: not checked live.
- After the compaction the next request writes the short history to the cache again (ticket 10: 56.5% of the
  next prompt, measured on Max's transcripts). So a compaction costs one summary request plus one rewrite.

So, by Max's rule as he wrote it, the handoff alone is the cheaper path when it replaces the compaction; whether
compact.window stays in lean-long beside the handoff is an open gate (plan item 13) and his.

## When compaction fires

- Threshold = (window - 20,000) x CLAUDE_AUTOCOMPACT_PCT_OVERRIDE/100 for large windows; this host sets 92. Seen
  live 2026-11-28, CLI 2.1.332, from the stream's `autocompact_state` event: window 300,000 gives effective_window
  280,000 and threshold 257,600; with the override at 70, threshold 196,000; window 400,000 gives 380,000 and
  349,600. A small window does not follow the formula: window 100,000 gives effective_window 80,000 and threshold
  67,000, not 73,600 (seen live 2026-11-28, CLI 2.1.332). All four points fit threshold = min(effective x PCT,
  effective - 13,000) (inferred from the four points; not read in the binary).
- So at window 300,000 compaction comes 42,400 tokens under the window, and about 12,400 under the cache.handoff
  size trigger of 270,000: the handoff's size check is nearly dead beside compact.window (research note r06 F10;
  read in code, not seen live).
- PreCompact exit 2 skips a compaction at zero cost, manual and auto (seen live 2026-11-24, CLI 2.1.331, r06 F12).

## Idle compaction: when the CLI refuses it

Read in the binary, 2026-11-24, CLI 2.1.331 (research note r14 part 2). The timer arms at a turn's end only in an
attended session whose last request wrote a 1-hour cache; it fires at 0.9 of the cache's life (about 54 minutes).
Refused, in this order, when: compaction is off; idleCompaction is off; precompute is off or unsupported (hostless
path only); the prefix changed; the cache is not 1-hour; the cache lapsed or the timer fired over 60 s late (a
sleeping computer); the context is small (under max(100,000, CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS, default
200,000), or the window less the load is under 100,000); a newer request came; the plan is near its limit (rate
limit status not "allowed"). Headless `-p` never arms it (read; matches every headless run here: not seen).

## What sets the TTL

Read in the docs and the binary, 2026-11-24, CLI 2.1.331 (r14 part 4), first match wins:
1. FORCE_PROMPT_CACHING_5M=1 (both buckets).
2. The bucket's env: CLAUDE_CODE_PROMPT_CACHE_TTL, CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL.
3. The bucket's setting: promptCacheTtl, subagentPromptCacheTtl.
4. A subagent's frontmatter `experimental.cacheTtl` (1h ignored on usage credits).
5. ENABLE_PROMPT_CACHING_1H=1.
6. Default: main conversation 1 hour on a subscription within plan usage, 5 minutes on usage credits or an API key;
   subagents, workflows, forks, compaction and titles 5 minutes.

Measured on this session's transcripts (r14, 2026-11-24): main conversation writes all 1-hour, subagent writes all
5-minute. Seen live 2026-11-28: the haiku run above wrote 1-hour for the main turn and 5-minute for the summary.
A 1-hour write is 2x input price, a 5-minute one 1.25x (read, pricing page). Once the plan is used up and usage
credits apply, the main bucket drops to 5 minutes by itself, and idle compaction and the 50-minute handoff both
stop making sense (read; not checked live).

## Not checked

- The cold compaction's cost on this host (needs a wait past the TTL: about 7 minutes with a 5-minute cache).
- Any plan-meter reading of a compaction: the meter here moves in 1-point steps of a shared 7-day window.
- Idle compaction itself: it needs an interactive session left about 54 minutes.
