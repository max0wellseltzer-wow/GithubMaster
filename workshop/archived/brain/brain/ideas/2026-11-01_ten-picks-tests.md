# Ten picks: claims worth testing against our receipts (2026-11-01)

Sources: final-touch prompt, lean-experiments.md ("LE"), GUIDE, digests d02, d08, d09, d10, d12, d13, d14, d15, d16. Digest text is secondhand: a reader agent summarised each source, I did not see the raw texts. Savings are upper bounds in share of the ~$1,500 list-price week (LE), and every "max saving" figure is my guess unless a source number is quoted. Field names (cache_creation_input_tokens, cache_read_input_tokens, ephemeral_1h_input_tokens, output_tokens) are as the digests name them; confirm in our transcripts before scripting.

## Could not read
- Pick 4's "mod's type file / index.d.ts": GUIDE and the digests do not cover it, and I did not open raw texts or the mod. Pick 4 below rests on the docs digests only.
- Pick 1, 3, 5, 8, 10 papers: digests say "first 40k" (Don't Break the Cache, Complexity Trap, 2602.11988, RLM, METR arXiv); the rest of each paper is unread. TRACE (2608.06503) and Harbor talk digests are short.
- Pick 6/7/9: Harbor talk read; Hamel/Shreya podcast only first 40k; OSTEP and Denning are "passages". No raw text opened by me.
- Nothing is a raw-text read. I did not search the masking backtest file; "94.6% result cut saves 12-14%" is a digest remark (d14), not a file I saw.

## Pick 1 Don't Break the Cache (+ caching items d09, d12)
1. Dynamic content or mid-session prefix changes (timestamps, tool-list edits, key order) cause cache rewrites. Confirm/kill: per-turn cache_creation_input_tokens; a spike near the full prefix on a turn that is not after compaction = prefix change. Settled by LE? Partly: 5 min main cache and keep-warm pings are dead; no census of prefix breaks by cause. Max saving: unknown; digest says cache writes are about half our bill, so each avoidable rewrite is costly (up to 10-25% of week, guess).
2. 1 h cache is actually applied (ENABLE_PROMPT_CACHING_1H=1). Check ephemeral_1h_input_tokens on turn 1 then cache_read after. Settled? LE says "1 h subagent cache 4-6% dearer" (dead) but not whether main 1 h flag lands. Saving: 0 if already on.
3. Subagents start cold (5 min cache, short-lived never reuse): compare cache_read share, main vs subagent transcripts. Settled: "moving results to subagents (0)", not cold-start share. Saving: 1-3% (guess).
4. Parallel first requests all pay the write (stagger the fan-out). Count sibling subagents starting within seconds that each have large creation. Not settled. Saving: small.
5. Savings scale with prefix size, not tool count; below 1,024 tokens nothing caches. No test needed (not our regime).

## Pick 2 Manus (+ Lance Martin notes)
1. KV-hit rate is the top metric (cached tokens ~10x cheaper). Confirm: cache_read / (read+creation+input) per session from transcripts. Not settled as a ratio; LE says plan meter tracks list price. Saving: tells where to look, none by itself.
2. Stale tool results replaced by file-path references (restorable compression). Our mod already stubs repeat reads (LE: harness repeat-read hook dead). Settled for repeat reads only. Saving: unknown, see Pick 3 backtest.
3. Todo-file recitation cost Manus one third of actions. Test: count todo/notes tool calls per session in our transcripts. Not settled. Saving: only if we recite; likely 0 for us.
4. Mask tools rather than remove; keep tool set under 20. Ours is deferred (ToolSearch). No test; already-have.

## Pick 3 Complexity Trap + TRACE
1. Observation masking (window 10) halves cost with equal solve rate (JetBrains, non-Claude, SWE-agent). Digest d14 says our backtest of a 94.6% result cut saved only 12-14%. LE does not name masking. Test: replay transcripts, count cost of old tool results at 0.05-0.1x cache-read vs the cache rewrite caused by editing the prefix (clearing invalidates cache, d09 context editing). Likely answer: in the paper, no prompt caching or a cold-cost model; here a cached prefix is read cheaply and masking breaks it. That gap is a hypothesis, not tested. Max saving: 12-14% by our own backtest (per digest).
2. Summaries lengthen runs 13-15% and miss cache. Test: turns after /compact vs matched turns before; our auto-compact is off (LE/d09 mentions). Settled: auto-compact off; not measured length effect. Saving: 0-2%.
3. FIFO truncation matches summary at 4k-16k budgets (TRACE). No test fits (our windows are 100k+). Reject.
4. Hybrid delayed summary: window tuned per scaffold; naive N=21 got worse. Needs a script to try; same cost as test 1.

## Pick 4 Claude Code manuals (docs only; type file unread)
1. Idle background spend (prompt suggestions, session recap, goal check-ins, cross-session messages). Test: set CLAUDE_CODE_GOAL_CHECKIN_MINUTES=0, turn off prompt suggestions; compare idle-period usage rows in transcripts before/after a week. Not in LE. Max saving: small, 0.5-2% (guess).
2. Idle session over 200K gets compacted before the 1 h cache expires, possibly clashing with auto-compact off. Test: search transcripts for compaction events at idle. Not in LE (status line /handoff at 175k is). Saving: unknown.
3. /model switch or effort change mid-conversation rebuilds the whole cache. Test: transcripts, turns where model/effort differ from previous turn and creation spikes. Not settled. Saving: small to 5% (guess), free to avoid.
4. omitClaudeMd on custom subagents; Explore/Plan already skip CLAUDE.md. Test: first-turn tokens of a custom subagent with and without. LE: narrow overrides of Explore/general-purpose dead ($0.75 over 8 days). Saving: tiny.
5. Auto mode sends a 51,000-token request per reviewed command (LE fact). Test: count reviewed commands per week; compare allowlist/default mode. Not tested as an alternative. Saving: unknown; LE says hidden classifier charge per tool is dead for the meter (climb unchanged at 57 vs 249 commands), so check before claiming.

## Pick 5 Anthropic context-engineering, prompting best practices, AGENTS.md studies
1. LLM-generated or long context files add 20-23% cost for no success gain (ETH; 138 tasks). LE: CLAUDE.md HTML comments cost 0; paths rules cost 0 until touched; plain text ~1 token / 3.4 chars. Test: delete lines, size in tokens × turns × read weight. Mostly settled arithmetic. Saving: bounded by CLAUDE.md size; small unless file is long.
2. Opus 5 over-verifies if told to verify; remove "verify before finishing" lines. Test: output_tokens per task with/without line on the benchmark. Not in LE (LE: short "work leanly" brief dead). Saving: unknown.
3. Subagent damping prompt ("work directly for simple, single-file tasks"): count Task spawns per session. Not settled (only overrides of built-ins tested). Saving: subagent runs cost up to 15x chat (Anthropic, vendor).
4. Parallel-tool-calls block raises parallel use to ~100% (vendor, no numbers). Test: calls per turn. Not settled. Saving: fewer turns, small.
5. Tool-result clearing as lightest compaction. Same test as Pick 3 #1.

## Pick 6 Evals (Hamel/Shreya, Harbor)
1. Run the oracle (known-good) first. LE already did this ("first sql and intervals verifiers were wrong"). Settled; keep as rule.
2. Error analysis on our failures: read ~100 traces, note first upstream error, cluster. Test: count of failures per mode from our history. Not done. Saving: indirect; finds retry waste. LE: Read cap saves 2% but costs 2% in retries is the kind of finding.
3. pass@k with a same-config null pair. Prompt already demands it; LE has no null-pair number yet. Not settled. Saving: 0 directly, gates every other test.
4. A one-line prompt rule (use SQL for aggregates) cut tool calls with rewards unchanged (Harbor demo, small fixture, no numbers). Weak; apply only as a test design.

## Pick 7 Routing (Qu, FrugalGPT, RouteLLM)
1. Verify-then-escalate beats predicting the model: executed tests correlated 0.85 with correctness, same-tier LLM judge negative (Qu, 164 tasks). Our number: LE benchmark, 6 tasks, all passed: Haiku high $0.037, Sonnet low $0.199, medium $0.209, Opus medium $0.757, Fable $1.955. Test: replay real past tasks on Haiku with the executed verifier; count escalations. Not settled (benchmark only shows pass, not escalation rate). Max saving: large, up to ~5x on tasks Haiku passes. CONFLICT: digests note Max ruled out cheaper subagents/routing; the final prompt reopens it. Ask Max before applying.
2. Predictive routers recover none of the gain (Qu). No test needed; confirms we do not train a router.
3. FrugalGPT / RouteLLM are 2023 chat/QA benchmarks. No test. Reject.

## Pick 8 RLM, Code Execution with MCP (+ Arize code mode)
1. Keep big data out of context (print prefix and length only). Our shell output is already capped; LE says Bash filters give 1-6%, "moving results to subagents (0)". Mostly settled. Test remaining: share of tokens by tool (SWE-Pruner says reads are 76% of tokens). Saving: bounded by our read share.
2. Code mode: 43% fewer tokens / 31% lower cost (Arize, one run, no detail). Not testable without a harness change; reject unless a script call replaces many tool calls.
3. Tool search 77K to 8.7K: already have (ToolSearch).
4. WebSearch hidden sub-request ~14k tokens, $0.05-0.10 (LE fact). Test: count WebSearch calls per week in transcripts × cost. Saving: that count × $0.05-0.10 (deny rule or prefer WebFetch).

## Pick 9 Denning / OSTEP
No test. Both digests (d16) say it is a general analogy (miss rate dominates cost). Our own cache-write finding already says the same. Blunt: reading adds nothing measurable; skip.

## Pick 10 Feynman / METR
1. "Reproduce baseline before changing a variable" and "null pair": the same-config repeat is the test. Confirm: spread of cost for two identical runs. Not settled. Saving: 0, but it decides which of the ≈ 1-6% effects in LE (Bash filters, notice batching) are real.
2. Self-reported speedup is unreliable (felt 20% faster, measured 19% slower; 16 devs, 246 tasks). Our version: dollars per verified task, not feel. Already the plan. No new test.

## Ranked: 15 tests left (saving per dollar of testing, my estimates)
Each is a script over transcripts (no cost beyond local CPU, under 3.9 GB RAM) or one settings change. Where a live run is needed I say so.
1. Cache-break census by cause (P1 #1, P2 #1). Script; $0. Biggest possible: cache writes are about half the bill (digest-quoted).
2. Model/effort switch rebuilds (P4 #3). Script; $0. Fix is a habit, up to ~5%.
3. Token share by tool, reads vs rest (P8 #1). Script; $0. Bounds every filter idea.
4. Masking backtest reconciliation with cache weights (P3 #1). Script; $0. Own backtest says 12-14%.
5. WebSearch count × $0.05-0.10 (P8 #4). Script then a deny rule; $0.
6. Idle spend settings: CLAUDE_CODE_GOAL_CHECKIN_MINUTES=0, suggestions off, plus idle-compaction search (P4 #1, #2). Settings change; $0; 0.5-2%.
7. Subagent cold-start and fan-out stagger (P1 #3, #4). Script; $0; 1-3%.
8. Auto-mode 51k review request avoided by allowlist (P4 #5). Settings change; about $1-2 to measure; size unknown.
9. Haiku-first with executed-verifier escalation on past tasks (P7 #1). Needs a live replay, maybe $5-15; potentially the biggest dollar saving; needs Max's ruling first.
10. Subagent damping + parallel-calls prompt block (P5 #3, #4). Prompt change; benchmark ~$1-2.
11. Remove "verify before finishing" lines (P5 #2). Same benchmark; ~$1-2.
12. Post-compaction re-read/skill re-injection cost (P4/d09: 5 files, 5k per skill, 25k total). Script on first post-compact turn; $0; small since auto-compact is off.
13. Same-config null pair on the benchmark (P10 #1). ~$1 on Haiku/Sonnet low; gates tests 10, 11, 14.
14. CLAUDE.md line ablation (P5 #1). Arithmetic first; live run $1-2; small.
15. Logging proxy (ANTHROPIC_BASE_URL) to see requests the receipt omits (from d10/d13 digests). ~$0 setup; find unknown hidden calls like the 51k review.

## Picks that give no test
- Pick 9 (Denning/OSTEP): none, analogy only.
- Pick 6 #4, Pick 2 #3-4, Pick 3 #3: no test or already have.
- Pick 7 FrugalGPT/RouteLLM: none (2023 benchmarks); only Qu's verify-then-escalate gives a test.
- Pick 10 METR: a method lens, not a test with a number.
