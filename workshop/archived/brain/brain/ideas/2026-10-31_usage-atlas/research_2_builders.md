# Research 2: how agent builders handle token economics (dated 2026-10-31)
R = page fetched and read (via WebFetch extraction); S = search snippet only.

## Measured numbers by source
1. Manus, "Context Engineering for AI Agents" (mid-2025; page undated in fetch) R
   https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus
   - Input:output about 100:1; about 50 tool calls per task; cached 0.30 USD/MTok vs uncached 3 USD/MTok (Sonnet), 10x.
   - KV-hit rate called "the single most important metric" (no figure given).
   - Techniques: stable prefix (no timestamp), append-only + deterministic serialization, mask tools with logit masking
     (not remove), filesystem as unlimited context with restorable compression (keep URL/path, drop body), recite todo.md,
     keep errors in context, vary few-shot formatting.
2. Anthropic, "Code execution with MCP" (2025-11-04) R
   https://www.anthropic.com/engineering/code-execution-with-mcp
   - 150,000 -> 2,000 tokens (98.7%); 10,000-row sheet -> agent sees 5 rows. Needs sandbox.
   - Independent check, AIMultiple (page updated 2026-10-16), 50 runs/arm, GPT-4.1, 63 tools: input tokens 15,417 -> 3,310
     (-78.5%), output 87 -> 192, total -77.4%, same 100% success, latency +7%. R
     https://aimultiple.com/code-execution-with-mcp
3. Anthropic, "Effective context engineering" (2025-09-29) R
   https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
   - Compaction; tool-result clearing ("safest, lightest"); note-taking; sub-agents explore tens of thousands of tokens
     and return 1,000-2,000; just-in-time retrieval (paths/greps not preloads). Claude Code: CLAUDE.md upfront, rest via glob/grep.
4. Anthropic, "Advanced tool use" (2025-11-24) R
   https://www.anthropic.com/engineering/advanced-tool-use
   - Tool search: 77K -> 8.7K tokens (-85%); accuracy Opus 4 49->74%, Opus 4.5 79.5->88.1%.
   - Programmatic tool calling: 43,588 -> 27,297 tokens (-37%) on research tasks.
5. Anthropic, context editing + memory tool (2025-09-29) R
   https://claude.com/blog/context-management
   - 100-turn web search: context editing cut tokens 84%; with memory tool +39% task performance, editing alone +29%.
6. Anthropic, "Multi-agent research system" (2025-06-13) R
   https://www.anthropic.com/engineering/multi-agent-research-system
   - Agents use about 4x chat tokens, multi-agent about 15x; token use explained 80% of BrowseComp variance.
     Subagents write outputs to files and pass back light references.
7. Anthropic / Claude Code team, "Lessons from building Claude Code: prompt caching is everything" (2026-04-30) R
   https://claude.dev/blog/lessons-from-building-claude-code-prompt-caching-is-everything/
   - Layout static->dynamic; updates go as <system-reminder> in the next message, not the system prompt; never change
     tools/models mid-session (Explore subagents run on Haiku); plan mode is a tool, not a tool swap; deferred MCP stubs
     (defer_loading); compaction forks the parent's exact prefix (cache read at 1/10 price, summary about 20k tokens);
     they alert on cache hit rate and declare SEVs. "A few points of miss rate" matter.
8. Claude Code docs: costs + prompt-caching (read 2026-10-31; versions v2.1.2xx-3xx) R
   https://code.claude.com/docs/en/costs  and  https://code.claude.com/docs/en/prompt-caching.md
   - Average about 13 USD per developer-day; 90% of users under 30 USD/day.
   - Long context: every request re-sends the whole conversation, read at cached rate. A one-line question late in a
     day-long session still draws the whole conversation.
   - Hit-rate meter: `/usage` "Prompt cache (main)" line (v2.1.251+); statusline `prompt_cache` object.
   - Cache killers: model switch, effort change (not on 5.x models), fast mode toggle, adding/removing MCP server or
     tool deny when tools not deferred, compaction, many images, CC upgrade, idle past TTL. Cache keepers: CLAUDE.md edit
     (does not apply either), skills, plan mode, output style, /rewind, /recap, fork.
   - TTL: main conversation 1h on subscription within plan, else 5m; set `promptCacheTtl` / CLAUDE_CODE_PROMPT_CACHE_TTL;
     subagents `subagentPromptCacheTtl` (default 5m).
   - `idleCompaction` setting can compact an idle 1h-TTL session; `/compact` at natural break; `/rewind` beats compact.
   - Auto-compact window levers (model-config page): `autoCompactWindow` setting, `/autocompact 200k`, `--autocompact`,
     CLAUDE_CODE_AUTO_COMPACT_WINDOW (100K..1M); CLAUDE_CODE_DISABLE_1M_CONTEXT=1 keeps sessions at 200K. 1M is now default
     on Sonnet 5+/Opus 4.7+/Fable.
   - Docs' own recipes: PreToolUse hook rewrites test commands to show failures only (10,000-line log -> hundreds of tokens);
     subagents with `model: haiku`; skills instead of CLAUDE.md prose; keep CLAUDE.md under 200 lines; MCP tool search
     deferred by default; prefer CLI over MCP; code-intelligence plugins (LSP) to cut file reads; /usage recommendations
     with "f to fix".
9. Cursor, "Dynamic context discovery" (2026-01-06) R
   https://cursor.com/blog/dynamic-context-discovery
   - A/B: MCP tool descriptions synced to a folder -> 46.9% fewer total agent tokens in runs that called an MCP tool
     (significant, high variance). Long tool outputs written to files and read with tail; chat history as files after
     summarisation; skills by name+description only; terminal sessions as files.
10. Cursor, "Improving agent with semantic search" (2025-11-06) R
    https://cursor.com/blog/semsearch
    - Accuracy +12.5% avg (6.5-23.5%); code retention +0.3%, +2.6% on 1,000+ file repos; dissatisfied follow-ups +2.2% without it.
    Not a token number, but fewer wrong turns.
11. Cursor, "Instant apply" (2024-05-14) R
    https://cursor.com/blog/instant-apply
    - Full-file rewrite beats diffs for accuracy ("diffs force the model to think in fewer tokens", line-number errors);
      speculative edits about 1000 tok/s, 13x vs vanilla Llama-70B. Search/replace hunks (Aider style) are the fallback.
      So: diff formats trade tokens for accuracy; this is a speed result, not a cost win.
12. JetBrains Research, "The Complexity Trap" (arXiv 2508.21433, v1 2025-08-29, v3 2025-10-27; NeurIPS 2025 workshop) R
    https://arxiv.org/html/2508.21433v3 and https://arxiv.org/abs/2508.21433
    - SWE-agent, SWE-bench Verified, 5 models. Observation masking (keep last M=10 observations, replace older tool outputs
      with placeholder, keep reasoning/actions) cut cost 41-57% vs raw, and solve rate about equal to LLM summary.
      Qwen3-Coder 480B: 53.4% raw -> 54.8% masking ($1.29 -> $0.61), summary 53.8% ($0.64).
    - Observations about 84% of an average turn. Summarisation lengthens runs 13-15% (the summary hides stop signals);
      summary calls are 0.65-7.2% of cost. Hybrid (N=43, M=W=10): -7% vs masking, -11% vs summary.
    - Caveat: masking changes the prefix, which breaks the prompt cache; the paper does not model cache pricing (my reading
      of the setup; not stated in what I read). OpenHands needed M=58 (tuning needed).
    (JetBrains blog 2025-12 returned 403, only the paper was read.)
13. Lumer et al., "Don't Break the Cache" (arXiv 2601.06007, 2026-01-09, v2 2026-01-31) R
    https://arxiv.org/abs/2601.06007 ; summary at https://codex.danielvaughan.com/2026/06/19/dont-break-the-cache-prompt-caching-research-codex-cli-cost-latency-optimisation-agent-loop/
    - 500+ sessions, OpenAI/Anthropic/Google: caching cuts API cost 41-80%, TTFT 13-31%. Full-context caching can raise latency;
      system-prompt-only or "exclude dynamic tool results" is steadier. Codex tips: don't edit AGENTS.md mid-session; set
      auto-compact at 70-80%; bound tool_output_token_limit; pin MCP versions; keep requests inside TTL.
14. Factory, "Evaluating context compression" (2025-12-16) R
    https://factory.com/news/evaluating-compression
    - 36,611 production messages; probe grading by GPT-5.2. Overall 3.70 Factory (anchored iterative: summarise only newly
      dropped span, merge into persistent summary), 3.44 Anthropic, 3.35 OpenAI. Compression 98.6 / 98.7 / 99.3%. All weak on
      artifact trail (2.2-2.45/5): keep file lists outside the summary. Vendor-run.
15. Cognition, SWE-grep (2025-10-16) R
    https://cognition.com/blog/swe-grep
    - RL-trained small retrieval subagent, up to 8 parallel tool calls x 4 turns max vs 10-20 serial turns; over 2,800 tok/s
      (mini) vs Haiku 4.5 140 tok/s; Windsurf/Devin spent over 60% of first turn on retrieval before. Returns files+line
      ranges, not prose, to protect main context. No token counts. Locked to Windsurf.
16. Cognition, "Multi-Agents: What's Actually Working" (2026-04-22) R
    https://cognition.com/blog/multi-agents-working
    - Read-only subagents (code search, review with clean context) work; writes stay single-threaded; "smart friend"
      escalation shares a fork of full context. No cost numbers. Earlier essay "Don't Build Multi-Agents" (2025-06) S:
      https://cognition.com/blog/dont-build-multi-agents
17. GitHub Copilot, "Smarter with fewer tools" (2025-11-19) R
    https://github.blog/ai-and-ml/github-copilot/how-were-making-github-copilot-smarter-with-fewer-tools/
    - 40 built-in tools -> 13 core + virtual groups; embedding routing: tool-use coverage 94.5% vs LLM-select 87.5% vs static
      69.0%; resolve rate +2-5 pts; latency about 190-400 ms lower. No token figure given (a third party guessed 10.5k/request for 65 tools, S).
18. Sourcegraph changelog (2026-03-16) R
    https://sourcegraph.com/changelog/token-efficient-tools
    - Tool output JSON -> compact plaintext, about 30% fewer tokens, no relevance loss.
19. Cline v3.25 (2025-08-15) R
    https://cline.bot/blog/cline-v3-25
    - Auto Compact summarises near the limit; Focus Chain re-injects a todo checklist every 6 messages. Claim: 5M tokens of
      work in a 200k window. No cost numbers. Duplicate-file-read collapsing appears only on a vendor blog (S, unverified).
20. Aider repo map (2023-10-22) R
    https://aider.chat/2023/10/22/repomap.html
    - Tree-sitter definitions + graph ranking (files as nodes, references as edges), fitted to --map-tokens default 1k.
      Third-party: budget max(1024, min(max_input/8, 4096)), x2 when no files added (S, fast.io; unverified).
21. Replit via ZenML summary (2025) R
    https://www.zenml.io/llmops-database/building-fully-autonomous-coding-agents-for-non-technical-users
    - Most tasks fit in about 200k tokens via compression; subagents start in fresh context and return only output; plans on
      the file system; parallel agents duplicate about 80% of shared context. No caching/routing info.
22. TinyFish (2026-07-01) R
    https://www.tinyfish.ai/blog/agentic-coding-context-vs-tokens-subagents
    - Fresh subagents: clean main context but highest total tokens (re-discovery); forks avoid re-discovery. No numbers.
23. Amp (S): Oracle kept out of the system prompt to avoid cost; per-thread cost in UI. https://ampcode.com/news/oracle
24. OpenAI harness engineering (2026-02-11) S (page 403): AGENTS.md as ~100-line table of contents + docs/ for progressive
    disclosure. https://openai.com/index/harness-engineering . "Unrolling the Codex agent loop" 403; only secondary summaries
    (old prompt must be exact prefix of new; compaction conflicts with cache).
25. Gemini CLI (S): compression threshold default shown as 0.7 on one doc page and 0.5 on another; experimental tool-output
    masking (unverified); issue #23906 asks 20%. https://geminicli.com/docs/get-started/configuration ,
    https://github.com/google-gemini/gemini-cli/issues/23906
26. Augment (S): Context Engine MCP, claims 30-80% quality gains, no token number. https://augmentcode.com/blog/context-engine-mcp-now-live
27. Windsurf: only via SWE-grep (item 15). Not found elsewhere.

## Relevance to a cache-read-dominated bill
Cache read cost = (context tokens per request) x (requests). Levers: shrink the average context (clear, lower compaction
window, mask/offload tool output, move work to subagents/forks), cut request count (batch calls, programmatic tool calls,
specific prompts), and keep hits high (don't break prefix) so reads stay at 1/10 price rather than becoming writes.
Note: masking/clearing rewrites the prefix, so each clear costs one rebuild (CC calls these "expected rebuilds"). Do it in
bulk and rarely (the API's context-editing clears in chunks for that reason; Anthropic docs describe thresholds).
