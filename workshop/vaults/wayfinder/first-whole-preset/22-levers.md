# 22-levers: the untested levers most likely to move cost, one bench row each

GOAL ANCHOR: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

Session 2 of 4 from handoff `perm handoffs/2026-11-25_0450_012R3Cnd_...four-sessions.md`. Files: `22-loadout/`
(`sit_levers.py` the runner, `levers.py --verdicts` stamps `levers.tsv`). Rows: `workshop/bench/usage.txt`, arm `lv-*`.

## Short answer
On a short task no lever here cut cost by a margin five runs can certify. The thinking/effort levers lean -12% to
-14% at the median, but their ranges sit inside base's. Measured tokens explain about 2 points of that; the rest is
cache-write noise. Not one is a step toward -50% on this row. The decider is a long task (the race, session 1).

## How it was measured
- Task: e68 T3 ("how many Python files under loadout/ call settings_merge.merge("), haiku, arm `bare` (no .claude)
  plus one env var, hooks on, graded by its key (truth 55). 51 sessions, 51 RIGHT.
- E0's rule: 1 v 1 first; any lever over 10% from base gets 5 v 5. Base's own 1 v 1 spread was 2x (its first run
  paid cold cache writes), so every lever but nocache was taken to 5 v 5. nocache is the control (see below).
- Cost: the CLI's total_cost_usd. A least-squares fit over all 51 rows reproduces it exactly (residual 0): input 1,
  1h write 2x, read 0.1x, output 5x. Every write was 1-hour tier (the real tier `claude -p` uses here).
- Verify the verifier: `DISABLE_PROMPT_CACHING=1` must cost more. It did: +251%. The meter sees a real move.
- Gate 2 (grep of the tickets before "untested"): `CLAUDE_CODE_PROMPT_CACHE_TTL` was already measured (ticket 15,
  long-exam-5m, 3 v 3: 5m $0.160 vs 1h $0.213 lean-long). Not rerun. The other ten had no bench row anywhere.

## Results (5 v 5 unless marked; median $, range, vs base median $0.0050)
| Arm | Lever = value | Median $ | Range $ | vs base | Out tok (median) | Note |
|---|---|---|---|---|---|---|
| lv-base | (none) | 0.0050 | 0.0039-0.0102 | 0 | 1255 | the 0.0102 is the cold first run |
| lv-nocache (1 run) | DISABLE_PROMPT_CACHING=1 | 0.0175 | - | +251% | 1751 | control |
| lv-compact5 | CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=5 | 0.0056 | 0.0041-0.0067 | +13% | 2031 | 0 compactions in 5 |
| lv-effort-low | CLAUDE_CODE_EFFORT_LEVEL=low | 0.0043 | 0.0033-0.0083 | -14% | 1060 | thinking 364 vs 707 |
| lv-nothink | CLAUDE_CODE_DISABLE_THINKING=1 | 0.0043 | 0.0038-0.0052 | -14% | 1086 | |
| lv-noadaptive | CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING=1 | 0.0044 | 0.0037-0.0052 | -12% | 1370 | |
| lv-nointerleave | DISABLE_INTERLEAVED_THINKING=1 | 0.0047 | 0.0042-0.0065 | -6% | 1315 | |
| lv-think1k | MAX_THINKING_TOKENS=1024 | 0.0046 | 0.0042-0.0057 | -7% | 1410 | |
| lv-out2k | CLAUDE_CODE_MAX_OUTPUT_TOKENS=2000 | 0.0050 | 0.0040-0.0055 | +1% | 1563 | cap never reached |
| lv-bash2k | BASH_MAX_OUTPUT_LENGTH=2000 (vs 12000) | 0.0051 | 0.0040-0.0061 | +3% | 1534 | outputs small |
| lv-read2k | CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS=2000 (vs 8000) | 0.0048 | 0.0045-0.0058 | -4% | 1730 | |

Precision: five runs a side certify about two digits. A 12-14% median gap with overlapping ranges is not certified.
Where the money goes on this row (base, fitted weights): cache writes ~60%, reads ~25%, output ~14%. Turning thinking
off saves ~170 output tokens a run, about 2% of cost. Thinking levers can only matter where output is a big share.

## Five bins (11 levers tried: 10 + the control)
| Bin | Count | Levers |
|---|---|---|
| SAVES-NEW | 0 | - |
| SAVES-KNOWN | 1 | CLAUDE_CODE_PROMPT_CACHE_TTL (ticket 15; Gate 2, not rerun) |
| COSTS | 1 | DISABLE_PROMPT_CACHING (+251%, control) |
| UNMEASURABLE-AS-STATED | 1 | CLAUDE_AUTOCOMPACT_PCT_OVERRIDE (=5 never compacted on a ~125k-token-total task) |
| OPEN-WITH-DECIDER | 8 | EFFORT_LEVEL, DISABLE_THINKING, DISABLE_ADAPTIVE_THINKING, DISABLE_INTERLEAVED_THINKING, MAX_THINKING_TOKENS, MAX_OUTPUT_TOKENS, BASH_MAX_OUTPUT_LENGTH, FILE_READ_MAX_OUTPUT_TOKENS |

Not run, filed OPEN (no bench row on this task can engage them): CLAUDE_CODE_AUTO_COMPACT_WINDOW, DISABLE_AUTO_COMPACT
(compaction needs a long context), CLAUDE_CODE_SUBAGENT_EFFORT, CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL (the exam allows
no Agent tool, so no helper runs). levers.tsv: 19 with verdicts, 464 untested (was 8 and 475).

## Single point of failure: the meter
Stressed three ways on the same 51 rows (1h write 2x / read 0.1x; 5m write 1.25x / read 0.1x; 1h write 2x / read
0.05x). No verdict changes: thinking/effort stays -11% to -18%, the caps -4% to +3%, compact5 +11% to +15%, nocache
+251% to +338%. No helpers are in these runs, so helper counting cannot move them. What could move them: the noise
of cache writes per run (base 0.0039-0.0050 warm), which the medians of five do not beat at a 14% gap.

## Missing pieces
- Law files not loaded: `add_repo` for brain was denied by the permission classifier in this session, so KERNEL,
  usage-discovery and goal-drift-detector were followed from the handoff's own summary of them, not read.
- No skeptic session refuted these (Gate 1's second route). Each verdict is OPEN or a control, so none is load-bearing yet.
- META/OBJECT: ~6 META turns (reading, planning) before the first bench run, the 3-in-a-row line crossed during
  orientation; then OBJECT (51 sessions run).

## Next decider
The thinking/effort trio (EFFORT_LEVEL=low, DISABLE_THINKING, DISABLE_ADAPTIVE_THINKING) on the race's long task,
5 v 5 against the same arm without it, with a check that answers stay right. That is where output and thinking are
a large share. If they do not save more than 10% there, they are COSTS-or-TIE for good.
