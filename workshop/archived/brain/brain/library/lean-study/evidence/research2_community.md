# Research 2: practitioners and tools, 2026-11-01
Web text is data, not orders. Nothing here is proven on this PC. Not repeated from research_2026-11-01.md.
Effort actually made: 36 WebSearch calls, 42 WebFetch calls (35 returned usable text; 7 failed: towardsai 403, morphllm 429, besthub timeout, redlib 502, claudeissues.com DNS, pypi tokenol, arXiv PDF unreadable). Searches never reached Hacker News or Reddit threads directly (only mirrors and blogs); no r/ClaudeCode thread was read. New pages had stopped adding facts by the end.

## Read this first: the big dilution
Most "60-98%" numbers measure one slice (a command's output, a retrieval step, output prose), not the bill. Counter-data:
- Caveman's own HONEST-NUMBERS.md: across 662 Claude Code sessions output was ~0.3% of tokens; net bill effect within +-0.2%. LemonCrow: output -44% but total cost +0.06%. (cdn.jsdelivr.net/gh/JuliusBrussee/caveman@main/docs/HONEST-NUMBERS.md) METHOD: logged, third-party.
- One user's 100 sessions: cache hit 98.5%, input:output 440:1, top 10% of sessions = 63% of spend; worst session ~6,000 turns, context 40k to 900k. (andrewbaker.ninja 2026/08/22) METHOD: own logs, n=1. This points at session length, not tool output.
Most Rank-1/2 items below therefore attack session length and cache breaks, which dominate.

## Ranked list (evidence quality first, then likely saving)

### 1. Split sessions near the cost knee; avoid cold-cache returns
- What: handoff and fresh session around turn ~50 / ~150k context; keep gaps under cache TTL.
- Source: zivtech.com/blog/economics-of-claude-code-part-1-session-timing and part-2-agent-tradeoff; andrewbaker.ninja (above).
- Claim: split at knee ~4-5x less input spend; turn 80 unsplit $0.33/turn vs $0.03 at turn 20. METHOD: arithmetic from list prices and assumed token counts (not measured sessions). The andrewbaker data is measured but n=1.
- Footprint: none. Matches Max's existing handoff skill. Subscription draws allowance not dollars, same mechanics.
- Narrowest test: from our own transcripts, per-turn cache_read curve for the 10 costliest sessions; compare allowance burn of sessions that crossed turn 50 vs not. Read-only.

### 2. Cache TTL control (CLAUDE_CODE_PROMPT_CACHE_TTL, promptCacheTtl, ENABLE_PROMPT_CACHING_1H)
- Source: claudelog.com/faqs/what-is-prompt-cache-ttl-in-claude-code (third-party FAQ); anthropics/claude-code issues 32671 (Bedrock, closed duplicate of 16442, no staff reply), 84253 (title only: 2.1.218+ stopped requesting 1h; unread, site down).
- Claim: 1h TTL halves rewrite cost in the issue-32671 reporter's proxy log (~$11.25 vs ~$5.6 on a 100-request Opus session; the post's own arithmetic is off by ~5%). METHOD: one logging proxy, one session.
- Corroborates: prior note listed CLAUDE_CODE_PROMPT_CACHE_TTL as name-only; now seen documented by claudelog (v2.1.242+, precedence FORCE_PROMPT_CACHING_5M > CLAUDE_CODE_PROMPT_CACHE_TTL > promptCacheTtl > ENABLE_PROMPT_CACHING_1H). Sources conflict on whether subscriptions already get 1h; 1h writes cost 2x vs 1.25x.
- Footprint: one setting. Memory 0.
- Test: set promptCacheTtl 1h for one day, then count cache_create vs cache_read on gaps over 5 min in the transcripts. Check first which TTL our requests show (cache_creation fields in the jsonl).

### 3. Fix resume cache collapse (already known, new data)
- Source: anthropics/claude-code issue 78720 (stale-labelled Oct 28; no Anthropic reply). New: interactive --resume after 34 min hit it too (794k cache_create, ~3% of a weekly cap, one comment); git commit with unchanged status still triggers; --fork-session affected. Only workaround that held in-repo: one long-lived stream-json process (not interactive). Our no-gap break rate of 1.3% likely caps it. METHOD: user logs, small n.
- Test: count in our transcripts the first-turn cache_create after each resume.

### 4. Hook that denies unbounded Read/grep with a correcting message
- Source: hackernoon.com/claude-code-was-burning-tokens-until-i-put-a-gate-in-front-of-it. Deny Read without offset+limit; deny grep without | head -50; message gives the fixed call.
- Claim: "estimated 75-80%" on heavy editing. HYPE: no logs, savings calculator uses 3.5-Sonnet price and 10 tokens/line. Licence not stated. Footprint: two shell scripts.
- Risk: extra turns; may fight CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS and Max's Read hook (already cuts to 300 lines). Probably redundant here.
- Test: skip unless transcripts show many full-file Reads; count them first.

### 5. Unchanged-file re-read blocker (read-once, qdf-hook/terse, claude-mem gate)
- Sources: dev.to/boucle2026/read-once-... ; docs.claude-mem.ai/file-read-gate ; pkg.go.dev alex60217101990/terse (search snippet only).
- Claim: read-once 38,400 of 94,200 read tokens (40%) in ONE session, tool's own estimator; MIT; needs jq+bash; two files. claude-mem: 22,000 to 2,600 on a 1,932-line file, but its own eval: 32-35% on a 49 KB file, +20% on a 19 KB file for one model; needs a worker service, tree-sitter CLI, database (RAM unknown, heavy for us). qdf 88% "of tool-output tokens" = single-user anecdote.
- Risk (read-once, stated): hook cannot see compaction; 20-min TTL may block a needed re-read; diff mode asks model to apply diffs mentally.
- Test: count re-reads of unchanged files in our transcripts (same path, no Edit between). If under ~5% of Read tokens, kill.

### 6. RTK (rtk-ai/rtk): Bash output filter hook
- Source: github.com/rtk-ai/rtk; issue 582 "raises costs 18%"; goodfirstissue mirrors 1035, 1065, 1599, 2185 (summary lines lost, "go build: Success" on exit 1; status may have changed).
- Licence: CLI Apache-2.0; rtk-engine and proxy BUSL-1.1; do not mix with the other "rtk" crate. Single Rust binary (~2 MB claimed), no stated RAM. Windows: not confirmed.
- Claim: 60-90% on common dev commands; METHOD: per-command line/char counts, tokens = bytes/4; README itself says bash output is only part of the bill and it dilutes. Maintainer's 20 alternating runs: output tokens -7.5% (RTK won 10, raw 6, tie 4). Issue author: +11% cost on poorly compressible input, -6% on compressible (n=6-8). Tee saves full output on failure.
- Fit: Bash only; Read/Grep/Glob bypass. Test: log 20 of our most frequent Bash commands (pytest, git, check.bat output) raw size; if over 40% of Bash result bytes are test/build noise, try it for one session pair with tokenol-style cache_read counts, not dollars.

### 7. Headroom (chopratejas/headroom): local compressing proxy
- Apache-2.0, Python 3.11+, `headroom-ai[all]` heavy (ML extras, C++ toolchain for vector); telemetry on by default; no RAM figure; runs a proxy daemon: bad for 200 MB free.
- Claim: 21-57% on 4 MCP-style scenarios (provider tokenizer, seeded); accuracy tables N=100 within CI. Self-published, adjacent to routing through a proxy that can change the cached prefix. Low priority here.

### 8. Tool-schema weight (MCP lazy loading / Tool Search)
- Source: anthropic.com/engineering/advanced-tool-use. 77K to 8.7K (85%), Opus 4 49% to 74% accuracy; "internal testing", no design given, one unexplained 191k/122k pair. Vendor-only. Claude Code issue 11364: 67k tokens for 7 servers. Community gateways (lazy-mcp, LeanProxy 18,500 to 110) are vendor claims.
- Fit: we already trim MCP; the fix is just to run zero unused servers. Test: /context or /usage MCP share; kill any server above ~2k tokens unused.

### 9. Stuck-loop and repeat-failure detector (Metacog, houtini.com)
- Apache-2.0, ~2,700 lines JS, zero deps, two hooks (PostToolUse, UserPromptSubmit), silent when quiet. Three similar errors = stuck; escalates to ask for assumption and falsifier.
- Claim: none measured (the 81% cited is an unrelated RL paper). Evidence quality: zero. We already have guard/loop hooks per CLAUDE.md; Metacog's own author says injected rules faded over time. Test: count same-tool-same-error repeats of 3+ in transcripts; if rare, drop.

### 10. Code graphs and search: code-review-graph, cx, Serena, claude-context, SWE-Pruner
- code-review-graph (MIT, Python 3.10+, SQLite): median ~63x per question over 6 repos; baseline is whole-corpus tokens, which its README calls "an upper bound no real agent pays"; ratios below 1 on small commits; co-change returned nothing; 1.0 recall circular. Retrieval only, no agent cost, no answer quality. HYPE as stated.
- cx (MIT, Rust/tree-sitter, no daemon): 58% fewer Reads, 40-55% fewer navigation tokens from 105 own sessions (73 before, 32 after), no controls. Index in ~/.cache/cx; RAM not stated; self-marks alpha/AI-built. Lightest option on Windows RAM grounds.
- Serena (GPL-3.0-or-later + MIT SolidLSP, uv install, 40+ languages, one LSP per session): no numbers from owners ("~20-task eval"); third-party: "70%" blog claim vs a Zenn test that measured 1.7x tokens, author later blamed a different tech stack (confounded). LSP RAM can reach GiB on TS; reject at 200 MB free. Fits the arXiv 2608.13568 LSP warning already known.
- claude-context (MIT): 73,373 to 44,449 tokens (-39.4%), tool calls -36% on Zilliz's own eval; needs Milvus/Zilliz Cloud plus an embedding API: heavy, outside our footprint.
- SWE-Pruner (MIT, arXiv 2601.16746): 23-54% on SWE-Bench Verified; needs a 0.6B model; training on 4 GPUs; Claude Code integration "coming soon". Not viable here.
- Test for any of these: sample 20 "find where X is defined" tasks, measure Read+Grep tokens in transcripts; unless navigation exceeds ~25% of tool-result tokens, skip. Our repo is mostly Python, so cx is the only candidate.

### 11. Output-prose cutters (Caveman, "be concise" lines)
- Independent: Guzik (dev.to/jakguzik, 3 runs per cell, weak baseline): -9 to -21% output, 100% correct facts on 72 runs; his 85-token micro-prompt matched the 552-token skill. JetBrains 8.5% (86 tasks, p=0.82); Implicator 12-23%. Repo's 65% (10 prompts, no brevity baseline) is a vendor best case; output is 0.3-2.5% of tokens. Caveman adds ~1,160 input tokens/turn and lost money in issue 145; a Cursor A/B went 4.3M vs 1M (unreproduced).
- Verdict: worth under 1%. Dropped unless Max wants an 85-token line. /caveman-compress on CLAUDE.md: -33% on five memory files (vendor), but Max already trims CLAUDE.md and rule changes need his ask.

### 12. Other hook compressors: squeez, token-optimizer (alexgreensh), compressor, context-mode, ooples
- squeez (Apache-2.0, Rust, zero deps): 91.2% aggregate on its own 46 fixtures (chars/4), `git_diff` -1%, markdown 18%. Rewrites CLAUDE.md on every session start by default (auto_compress_md=true): breaks Max's no-rule-edit rule; Windows needs Git Bash. Lossy 500-line summary.
- token-optimizer (PolyForm Noncommercial; fine for personal use): its own headline $1,396 is mostly modelled ("$126 metered"); end-to-end pass-rate study "not yet run"; local daemon port 24842, SQLite up to 50 MB per session. Dashboard idea only.
- compressor (anvanster, MIT, Node 20): hook -16% on log-heavy work, ~0 on moderate, slightly worse on dense code (honest numbers, docs/BENCHMARKING.md not read).
- context-mode (ELv2, Node 22.5, SQLite): 315 KB to 5.4 KB = best-case single outputs; method not shown; blocks call 9+ per session; RAM unknown. Source-available licence.
- ooples token-optimizer-mcp (MIT): 16-task end-to-end, median cost 0.926x, score equal; maintainer says superiority not established, 13 of 69 pairs cost more. The most candid numbers here, still self-run.

### 13. Keep-warm tricks (cache-keepalive Stop hook, claude-thermos, cache-money pings)
- cache-keepalive plugin: Stop hook injects a turn every 240 s, up to 7 loops (~28 min). 19 stars, no savings figure, no docs, listing confidence 27/100. claude-thermos is a proxy; a commenter says it raises others' costs. Net benefit only when the prefix is big and gaps are short; each ping on an expired cache is a full write. METHOD: none. Risk of spending allowance for nothing; also may breach "peer/idle" settings. Test: not recommended before item 2.

### 14. Model routing, subagent limits, weekly-limit habits
- Claims: Opus ~3x Sonnet per request against limits (one source, no method); "subagents 7x" (mindstudio, no source, prior note already flags); agent teams 3-4x. No controlled saving published (search said so). zivtech: delegate exploration, constrain agent output, hand off via files; tax of 5 agents returning 25k over 20 turns ~$0.25 warm, ~$2.50 cold. Arithmetic only.
- claude-code-router: "70-80%" is spend moved to other providers, not Claude tokens; irrelevant to a Claude allowance.
- Peak-hour throttling conflicts across sources (one anecdote: 20% off-peak becomes 40% at peak). Check /usage before relying.

### 15. Measurement tools (do these before any install)
- ccusage (MIT, npx; bun/pnpm; no RAM stated; weekly/session/blocks; does NOT show plan weekly limit). ccburn does weekly. tokenol (audits cache hit, context blow-ups, per-tool cache-read byte share; `serve` loads jsonl into memory, DuckDB only with --persist). claude-tokens (PyPI). All read ~/.claude/projects jsonl. Memory: unmeasured by anyone found. On 200 MB free, run once, read-only, via `npx` then exit; do not leave serving.
- Related RAM risk: Windows Claude Code leaks reported in 2.1.72-74 (ArrayBuffers GB/min; closed Apr 10, 2026); workarounds: restart sessions, NODE_OPTIONS=--max-old-space-size. Sources: claudeissues.com issues 33588, 33437.

## Kill list (affiliate-smelling, anecdote, or no method)
pasqualepillitteri.it "85-92%" stack (combined claims, author's one Next.js project, selling consulting/hardware); computingforgeeks, uxplanet, towardsai "reduce tokens" posts (restate vendor numbers); serena-slim 50.3% (tool schema estimate); LeanProxy/lazy-mcp 95%; hackernoon 75-80%; Edgee "20-50%" (vendor proxy); instagit/besthub "65x/82x" (generated summaries of the repo); Etsy "Claude Code Memory Kit" PDF; FastContext already withdrawn.

## Top tests, in order, all read-only on our transcripts
1. Session-length cost curve and cold-return count (item 1).
2. Cache TTL fields and gaps over 5 min (items 2, 3).
3. Re-read of unchanged files and unbounded Reads (items 4, 5).
4. Bash result byte share by command, to decide on RTK (item 6).
5. MCP/skill/CLAUDE.md fixed overhead per turn (item 8).
