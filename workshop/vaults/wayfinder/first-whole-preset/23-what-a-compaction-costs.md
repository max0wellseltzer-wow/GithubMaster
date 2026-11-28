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
- Seen live 2026-11-28, CLI 2.1.332, haiku, 3 seeds (a range, not a measure): the cold cost. A conversation of
  about 100,000 tokens, a 5-minute cache, 400 s left idle, then `/compact`. The compaction request read only the
  shared 28,216-token prefix from cache, wrote 1,913, and sent 71,329 / 72,031 / 71,692 tokens as plain input:
  $0.0444 / $0.0435 / $0.0450 at list price, from 99,300 / 100,002 / 99,663 tokens down to 5,356 / 5,165 / 5,350.
  The ask after it then wrote about 8,500 more (8,667 / 8,415 / 8,614). Rows: workshop/bench/usage.txt on branch
  ghm/run-idle, lines 3560-3561, 3568-3569, 3576-3577 (t 15:10-15:11, sheet memory-exam.toml seed 1, between
  compact). Staying with no compaction, the same return wrote 71,883 to 100,179 tokens (lines 3464, 3471, 3478).
  So a cold compaction does not avoid the cold cost: it pays it as plain input instead of as a cache write.
- Seen live 2026-11-28, CLI 2.1.332, haiku, warm (no wait), 2 seeds on a 38,000-token talk: the /compact turn
  cost $0.0015 and $0.0018 (37,985 to 5,173 and 38,524 to 5,588 tokens). Rows: usage.txt on branch ghm/run-e1,
  lines 3467 and 3470. With one sentence of instructions it cost $0.0020 (37,412 to 5,621; ghm/run-e1b line 3459).
- After the compaction the next request writes the short history to the cache again (ticket 10: 56.5% of the
  next prompt, measured on Max's transcripts). So a compaction costs one summary request plus one rewrite.

So, by Max's rule as he wrote it, the handoff alone is the cheaper path when it replaces the compaction; whether
compact.window stays in lean-long beside the handoff is an open gate (plan item 13) and his.

The wave 3 runs (2026-11-28, CLI 2.1.332, haiku, list price) give both sides of that gate:
- Cold (after the cache lapsed), about 100,000 tokens, 3 seeds: a return after a handoff note wrote about 8,450
  tokens (8,448 / 8,453 with the prefix warm, 36,662 with it cold), against 71,329-72,031 sent by `/compact`.
  Whole run: handoff $0.03, compact $0.06, staying $0.06-0.08 (exams.txt on ghm/run-idle, t 14:37-15:11).
  Recall out of 15: handoff 15/15/15, compact 15/14/15, staying 15/15/14.
- Warm, about 38,000 tokens, 2 seeds: compaction was the cheaper one. Whole run: compact $0.0069 / $0.0070,
  handoff $0.0093 / $0.0093; recall handoff 15/15 twice, compact 15/15 and 14/15 (ghm/run-e1, usage.txt lines 3458-3471; page 21-e1.md there).
- Every count here is a lead or a range (2-3 seeds), and plan usage was not read: every row carries
  plan_void "null meter".

## When compaction fires

- Threshold = (window - 20,000) x CLAUDE_AUTOCOMPACT_PCT_OVERRIDE/100 for large windows; this host sets 92. Seen
  live 2026-11-28, CLI 2.1.332, from the stream's `autocompact_state` event: window 300,000 gives effective_window
  280,000 and threshold 257,600; with the override at 70, threshold 196,000; window 400,000 gives 380,000 and
  349,600. A small window does not follow the formula: window 100,000 gives effective_window 80,000 and threshold
  67,000, not 73,600 (seen live 2026-11-28, CLI 2.1.332).
- Re-seen 2026-11-28, CLI 2.1.332, haiku, six one-turn runs by the DOCS finisher ($0.0024 each), from the
  `autocompact_state` event, with CLAUDE_CODE_AUTO_COMPACT_WINDOW set and the override unset, 92 or 70:

  | window | override unset | 92 | 70 |
  |---|---|---|---|
  | 100,000 | 67,000 | 67,000 | 56,000 |
  | 300,000 | 267,000 | 257,600 | 196,000 |

  So the rule is threshold = min(window - 33,000, (window - 20,000) x override). With no override the CLI does
  not use 92%: it compacts 33,000 under the window (267,000 at 300,000). The streams are in the session
  scratchpad, folder docs-end/thr, files w<window>-p<override>.jsonl (scratch; lost when the container goes).
  The RUNS package saw the same four of these points and fixed doctorGHM.py and idle_handoff.limit() to this rule
  (branch ghm/run-proofs, commit 7f341bd, not merged on 2026-11-28).
- Not fixed yet: loadout/presets/presetGHM.py `compacts_at()` still computes (window - 20,000) x 0.92 when no
  override is given. It gives 73,600 at 100,000 (live: 67,000) and 257,600 at 300,000 with no override (live:
  267,000). Read in code on ghm/integration 3de8caf.
- So at window 300,000 compaction comes 33,000 under the window with no override (42,400 at 92%), and 3,000
  (12,400 at 92%) under the cache.handoff size trigger of 270,000. On ghm/run-proofs the handoff's size check
  follows the window instead: idle_handoff.limit() puts it 40,000 under the threshold (227,000 with no override,
  217,600 at 92%; its selftest, read in code, not seen in a session).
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

- The cold compaction's cost on sonnet or opus, and on a 1-hour cache (only haiku on a 5-minute cache was run).
- `presetGHM.py live` on a GithubMaster copy: the finisher's attempt was refused by the session's permission
  check, so the threshold table above comes from plain `claude -p` runs instead.
- Any plan-meter reading of a compaction: the meter here moves in 1-point steps of a shared 7-day window.
- Idle compaction itself: it needs an interactive session left about 54 minutes.
