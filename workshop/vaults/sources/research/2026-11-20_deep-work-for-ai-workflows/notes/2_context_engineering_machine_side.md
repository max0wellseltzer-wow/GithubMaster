# Context engineering for LLM agents: the machine-side analogues of deep work

Notes compiled 2026-11-20. Tags: [V] means I checked it on the primary page in this session. [S] means it comes from a secondary source or a search snippet. UNVERIFIED means I could not confirm it.

Access note: this session's network blocked research.trychroma.com, www.trychroma.com, dbreunig.com and arxiv.org. That means the Chroma "Context Rot" report, Breunig's posts, Lost in the Middle, NoLiMa and RULER are all [S]. I verified the anthropic.com, claude.com and platform.claude.com pages directly.

## Q0. Source log: articles read in full

### Takeaway
I read eight primary pages in full: six Anthropic engineering or news posts and two sets of platform docs (prompt caching and context editing/compaction). They agree on one thesis: context is a scarce attention budget, and the techniques that work all shrink or isolate what the model sees.

### Cited Findings
1. **"Effective context engineering for AI agents"**, Anthropic Applied AI team (Prithvi Rajasekaran, Ethan Dixon, Carly Ryan, Jeremy Hadfield). Published 2025-09-29. [V] — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
   - Context is "a finite resource with diminishing marginal returns" and works as an "attention budget" that every token depletes.
   - Context rot: as tokens increase, "the model's ability to accurately recall information from that context decreases". The cause is architectural, since attention creates "n² pairwise relationships for n tokens".
   - The goal is "the smallest possible set of high-signal tokens" that maximize the likelihood of the desired outcome.
   - Three techniques for long-horizon work: compaction, structured note-taking, and sub-agents. Sub-agents return "a condensed, distilled summary of its work (often 1,000-2,000 tokens)" after using "tens of thousands of tokens or more".
   - Just-in-time retrieval: keep "lightweight identifiers (file paths, stored queries, web links, etc.)" and load the data at runtime.
2. **"How we built our multi-agent research system"**, by Jeremy Hadfield, Barry Zhang, Kenneth Lien, Florian Scholz, Jeremy Fox and Daniel Ford. Published 2025-06-13. [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
   - Multi-agent (Opus 4 lead, Sonnet 4 subagents) beat single-agent Opus 4 by 90.2% on the internal research eval.
   - Token usage alone explains 80% of performance variance on BrowseComp. Token usage, tool-call count and model choice together explain 95%.
   - Agents use about 4x the tokens of chat. Multi-agent systems use about 15x.
   - The approach is a poor fit for tasks that need shared context or have many dependencies, and for most coding tasks.
   - The lead agent saves its plan to memory because context over 200,000 tokens gets truncated.
3. **"Code execution with MCP: Building more efficient agents"**, by Adam Jones and Conor Kelly. Published 2025-11-04. [V] — [Anthropic](https://www.anthropic.com/engineering/code-execution-with-mcp)
   - Most MCP clients load every tool definition upfront. With thousands of tools that can mean "hundreds of thousands of tokens" before the agent reads the request.
   - Intermediate results pass through the model. Example: a 2-hour meeting transcript adds about 50,000 extra tokens because it flows through twice.
   - Treating tools as a code API cuts one example from 150,000 to 2,000 tokens, "a time and cost saving of 98.7%".
   - Progressive disclosure: tools are laid out as files on a filesystem or found via a `search_tools` tool. Data is filtered in the sandbox, so a 10,000-row sheet reaches the model as 5 rows.
   - Intermediate state is persisted to files, and reusable code is saved as Skills.
4. **"Equipping agents for the real world with Agent Skills"**, by Barry Zhang, Keith Lazuka and Mahesh Murag. Published 2025-10-16. [V] — [Anthropic](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
   - Level 1: only name and description go into the system prompt at startup.
   - Level 2: the full SKILL.md is read when it is relevant.
   - Level 3+: linked files are read only when needed.
   - "the amount of context that can be bundled into a skill is effectively unbounded"
   - The post gives no token counts. It warns that malicious skills can exfiltrate data.
5. **"Writing effective tools for agents — with agents"**, by Ken Aizawa. Published 2025-09-11. [V] — [Anthropic](https://www.anthropic.com/engineering/writing-tools-for-agents)
   - "For Claude Code, we restrict tool responses to 25,000 tokens by default."
   - It recommends pagination, range selection, filtering and truncation, all with sensible defaults.
   - A `response_format` enum in a Slack example: detailed 206 tokens vs concise 72 tokens, "~⅓ of the tokens".
   - "More tools don't always lead to better outcomes". Consolidate tools and namespace them.
   - Return names rather than UUIDs. This reduced hallucinations.
6. **"Introducing advanced tool use on the Claude Developer Platform"**, by Bin Wu et al. Published 2025-11-24. [V] — [Anthropic](https://www.anthropic.com/engineering/advanced-tool-use)
   - 58 tools across 5 MCP servers cost about 55K tokens before the conversation starts. Anthropic has seen 134K tokens internally.
   - Tool Search Tool: about 77K drops to about 8.7K tokens, stated as an "85% reduction". The two figures actually work out to about 89%.
   - MCP-eval accuracy with Tool Search: Opus 4 went from 49% to 74%, Opus 4.5 from 79.5% to 88.1%.
   - Programmatic tool calling: 43,588 drops to 27,297 tokens (-37%). Tool-use examples: 72% rises to 90% on complex parameters.
   - Deferred tools are excluded from the initial prompt, so tool search does not break prompt caching.
7. **"Managing context on the Claude Developer Platform"** (context editing + memory tool launch). Published 2025-09-29. [V] — [Claude blog](https://claude.com/blog/context-management)
   - On the internal agentic-search eval, memory tool plus context editing scored +39% over baseline. Context editing alone scored +29%.
   - In a 100-turn web-search eval, token consumption fell 84%, and workflows completed that would otherwise have failed from context exhaustion.
   - The memory tool is file-based, client-side and persists across conversations. Sonnet 4.5 has "built-in context awareness".
8. **Claude platform docs (current as of 2026-11-20)**: prompt caching, context editing, compaction overview. [V] — [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching); [Context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing); [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction)
   - Cache pricing: 5-minute write is 1.25x base, 1-hour write is 2x, read is 0.1x (0.05x on Opus 5.5 and Sonnet 5.5).
   - Prefix order is tools → system → messages. Changing tool definitions invalidates the whole cache.
   - Tool-result clearing defaults: trigger at 100,000 input tokens, keep 3 tool uses.
   - Server-side compaction is now "the primary strategy". It comes in two kinds: on-demand compaction (beta `compact-2026-09-04`) and threshold compaction (`compact_20260112`).

Secondary-only sources (snippets; full pages blocked): Chroma "Context Rot" (Hong, Troynikov, Huber, 2025-07-14); Breunig "How Long Contexts Fail" and "How to Fix Your Context" (June 2025); Liu et al. "Lost in the Middle" (arXiv 2307.03172, TACL 2024); NoLiMa (Modarressi et al., ICML 2025); RULER (Hsieh et al., NVIDIA, arXiv 2404.06654). [S]

### Inferences
- Read together, these posts share one design rule: never let the main context hold anything it does not need for the current step. That is the machine version of Newport's "deep work = distraction-free concentration".

### Gaps
- I did not read the Chroma, Breunig, Lost in the Middle, NoLiMa or RULER pages in full because their hosts were blocked. All their numbers below are [S].

---

## Q1. Anthropic "Effective context engineering" (2025-09-29): exact claims

### Takeaway
Anthropic treats context as a depleting attention budget, with "context rot" rooted in n² attention. Its prescription is minimal high-signal tokens, just-in-time retrieval, and three long-horizon techniques: compaction, notes and sub-agents. Each technique maps onto a human deep-work practice.

### Cited Findings
- **Finite attention budget** [V]: context is "a finite resource with diminishing marginal returns", and every new token depletes the "attention budget". Mirrors: Newport's point that attention is the scarce resource, and Sophie Leroy's limited cognitive capacity. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Context rot** [V]: as context length grows, recall "decreases". Architecturally, n tokens produce n² pairwise relationships, so attention is "stretched thin". Mirrors: **attention residue**, where leftover material dilutes focus on the current task. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Guiding principle** [V]: find "the smallest possible set of high-signal tokens" that maximize the likelihood of the desired outcome. Mirrors: deep work's elimination of shallow inputs. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **System prompt at the "right altitude"** [V]: the "Goldilocks zone" between brittle hard-coded logic and vague guidance. Minimal does not mean short. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Tools** [V]: "bloated tool sets" are a common failure. Tools should be token-efficient and their functions should not overlap. Mirrors: **any-benefit mindset**, which loads a tool because it might help. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Examples** [V]: use "diverse, canonical examples", not a laundry list of edge cases. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Just-in-time retrieval** [V]: keep lightweight identifiers such as paths, queries and URLs, and load data at runtime with tools. A hybrid model is also described: Claude Code drops CLAUDE.md in upfront, and glob/grep pull everything else on demand. Mirrors: **external capture system / "second brain"**, which keeps references outside working memory until needed. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Compaction** [V]: summarize a conversation nearing the limit and restart with the summary. In Claude Code the model keeps "architectural decisions, unresolved bugs, and implementation details", discards redundant tool outputs, and continues with "the five most recently accessed files". Mirrors: **shutdown ritual / end-of-day handoff note**, which closes open loops into a summary so the next session starts clean. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Tool-result clearing** [V]: "one of the safest lightest touch forms of compaction". Old raw tool outputs are rarely needed again. Mirrors: clearing the desk and closing browser tabs. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Structured note-taking / agentic memory** [V]: the agent writes notes outside the context window and reads them back later. In the Pokémon example, the agent kept counts such as "Pikachu has gained 8 levels toward the target of 10" across thousands of steps. Mirrors: **Zeigarnik-closing "plan for open loops"**, where writing down the next step frees the mind (Masicampo & Baumeister). — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Sub-agent architectures** [V]: sub-agents explore with clean context windows and return a "condensed, distilled summary (often 1,000-2,000 tokens)" of work that consumed tens of thousands of tokens. Mirrors: **monastic / time-block wall**, where each deep task gets its own isolated room. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- **Technique selection** [V]: use compaction for long back-and-forth, note-taking for iterative work with milestones, and multi-agent for parallel exploration. — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

### Inferences
- The post explicitly ties quality to curation rather than window size. Bigger windows will "remain subject to context pollution" (paraphrase of the post's framing). That is the machine analogue of "more hours ≠ more deep work".

### Gaps
- The post gives no quantitative degradation curve. It defers to external research (Chroma) for that.

---

## Q2. Chroma "Context Rot" (2025): performance vs input length

### Takeaway
Chroma tested 18 frontier models. All of them degraded as input length grew, even on simple tasks. A focused ~300-token prompt beat the full ~113k-token history on LongMemEval for every model. Distractors and low needle-question similarity made the degradation worse. All of this is [S], because the primary page was blocked.

### Cited Findings
- Authors Kelly Hong, Anton Troynikov and Jeff Huber. Dated 2025-07-14. Tested 18 LLMs including GPT-4.1, Claude 4, Gemini 2.5 and Qwen3. [S] — [Chroma (blocked; via search)](https://research.trychroma.com/context-rot); [ZenML summary](https://www.zenml.io/llmops-database/context-rot-evaluating-llm-performance-degradation-with-increasing-input-tokens)
- LongMemEval: focused prompt about 300 tokens vs full prompt about 113k tokens. "All models" did significantly better on the focused prompt. [S] — [Chroma via search](https://research.trychroma.com/context-rot); [The Decoder](https://the-decoder.com/yet-another-study-finds-that-overloading-llms-with-information-leads-to-worse-results/)
- 306 questions from 3 LongMemEval categories, after filtering 38 ambiguous prompts. [S, single secondary source] — [ZenML](https://www.zenml.io/llmops-database/context-rot-evaluating-llm-performance-degradation-with-increasing-input-tokens)
- Failure styles differed: Claude models more often abstained or refused, while GPT models more often gave confident wrong answers. [S] — [The Decoder](https://the-decoder.com/yet-another-study-finds-that-overloading-llms-with-information-leads-to-worse-results/)
- The other experiments were also covered in secondary write-ups: needle-question similarity, distractor count, shuffled vs coherent haystack, and repeated-words replication. I could not get exact figures. UNVERIFIED (from memory of the report: lower semantic similarity and more distractors meant faster decay, and shuffled haystacks oddly scored *better* than logically coherent ones). — [Chroma](https://research.trychroma.com/context-rot)

### Inferences
- **Mirror: attention residue + interruptions.** Distractors resemble the needle but are wrong, like a half-related Slack thread. They do more harm than random noise, just as similar tasks produce more residue than dissimilar ones.
- Focused 300 tokens vs full 113k tokens is the cleanest machine analogue of "a single-task, closed-door session beats an open-plan office".

### Gaps
- Exact per-model accuracy numbers, the distractor effect sizes, and the shuffled-haystack result all need checking on the primary page (blocked here).

---

## Q3. Lost in the Middle and later long-context benchmarks: effective vs advertised length

### Takeaway
Position matters, giving a U-shaped curve: the start and end of the context are used best. Effective context is typically a fraction of the advertised window. On NoLiMa, 11 of 13 models claiming 128K+ fell below 50% of their short-context score by 32K tokens. On RULER, only about half (or four, depending on paper version) of the models stay satisfactory at 32K.

### Cited Findings
- **Lost in the Middle** (Nelson F. Liu et al., arXiv July 2023, TACL 2024). Performance is highest when the relevant information is at the beginning or end and degrades in the middle. In the 20/30-document settings, GPT-3.5-Turbo with the answer in the middle scored *below* its closed-book score of 56.1%. Models tested: GPT-3.5-Turbo, Claude-1.3, MPT-30B-Instruct, LongChat-13B. [S] — [TACL PDF](https://aclanthology.org/2024.tacl-1.9.pdf); [arXiv](https://arxiv.org/abs/2307.03172)
- Per-position figures of 75.8% (position 1) vs 53.8% (middle) come from a blog only. UNVERIFIED. — [inblog glossary](https://inblog.ai/glossary/lost-in-the-middle)
- **NoLiMa** (Modarressi et al., ICML 2025, arXiv 2502.05167). Needles require latent association, not literal word overlap. Of 13 models claiming ≥128K, 11 drop below 50% of their short-context baseline at 32K. The best, GPT-4o, fell from 99.3% to 69.7%. Effective length is defined as the longest context that keeps ≥85% of the base score. Llama 3.1 8B: effective 1K vs claimed 128K. Some summaries say "10 of 12" instead of 11 of 13, depending on version. [S] — [PMLR](https://proceedings.mlr.press/v267/modarressi25a.html); [arXiv v3](https://arxiv.org/html/2502.05167v3)
- **RULER** (Hsieh et al., NVIDIA, arXiv 2404.06654, COLM 2024). An earlier version says "only half" of the models handle 32K. A later version says only four models (GPT-4, Command-R, Yi-34B, Mixtral) stay satisfactory at 32K. README examples: Yi-34B claims 200K but is effective at 32K, and Mistral-7B claims 32K but is effective at 16K. Almost all models fall below threshold before their claimed length. [S] — [GitHub](https://github.com/nvidia/RULER); [arXiv](https://arxiv.org/html/2404.06654v3)
- Anthropic's multi-agent post notes the lead agent's context is truncated past 200,000 tokens, so plans are saved to memory. [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- **Mirror: "Lost in the middle" ≈ the serial-position effect** (primacy/recency in human memory), and ≈ "the middle of a long meeting". Practical rule: put the task and constraints at the start, and restate the current objective at the end. A handoff note or todo list re-stated at the tail does exactly this.
- Advertised context length is like "hours at desk". Effective length is like "hours of real deep work". Newport's estimate of about 4 hours/day is the human cap. The machine equivalent appears to be tens of thousands of tokens of reliable reasoning, not the full window.

### Gaps
- I could not retrieve Fiction.LiveBench numbers. It is a long-story comprehension leaderboard by Fiction.live that tracks scores at 0 to 120K+ tokens for frontier models. UNVERIFIED.
- I found no 2026 benchmark updates for Claude 5-era models on these suites.

---

## Q4. Anthropic multi-agent research system (2025-06-13)

### Takeaway
Spending more tokens across isolated contexts buys quality: tokens explain 80% of the variance. The cost is about 15x chat tokens, so it pays only for high-value, parallelizable, breadth-first tasks, not for tightly coupled work such as most coding.

### Cited Findings
- Multi-agent (Opus 4 lead + Sonnet 4 subagents) beat single-agent Opus 4 by **90.2%** on the internal research eval. [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- On BrowseComp, "token usage by itself explains 80% of the variance". Three factors (tokens, number of tool calls, model choice) explain **95%**. [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- Agents use about **4x** the tokens of chat interactions. Multi-agent systems use about **15x**. [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- Parallel tool calling (3-5 subagents in parallel, each running 3+ tools in parallel) cut research time by **up to 90%** for complex queries. A tool-testing agent that rewrote tool descriptions produced a **40%** decrease in task completion time. [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- **Not a good fit**: domains needing all agents to share the same context, or with many inter-agent dependencies. "Most coding tasks involve fewer truly parallelizable tasks than research." [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- **Handoff and memory**: the lead saves its plan to memory because context beyond 200,000 tokens is truncated. Agents summarize completed phases and store essentials externally before new tasks. Near the limit they spawn fresh subagents with clean contexts and a "careful handoff". Subagents write outputs to the filesystem and pass lightweight references, which avoids the "game of telephone". [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- **Mirrors:** subagent isolation ≈ **monastic/bimodal time block** (one sealed room per deep task). Phase summaries plus fresh context ≈ **shutdown ritual**. Filesystem artifacts instead of message relays ≈ **written handoff docs over hallway updates**. The "not for coding" caveat ≈ the deep-work warning that collaborative, tightly coupled work needs a shared whiteboard (Newport's "hub-and-spoke" architecture), not isolation.
- Since 15x tokens is the cost of isolation, the human mirror is that walling off time also has a price (slower responsiveness). It is worth paying only for high-value work.

### Gaps
- I found no published 2026 update with newer multi-agent ratios (Claude 5 era).

---

## Q5. Tool bloat, code execution with MCP, Agent Skills, advanced tool use

### Takeaway
Loading every tool and MCP server "just in case" can burn 55K to 134K tokens before any work starts and lowers tool-selection accuracy. On-demand loading recovers 85-99% of those tokens and raises accuracy. The techniques are tool search, code-execution APIs and progressive-disclosure skills. This is the machine version of rejecting the any-benefit mindset.

### Cited Findings
- 58 tools across 5 servers (GitHub 35, Slack 11, Sentry 5, Grafana 5, Splunk 2) use about **55K tokens** before the conversation starts. Anthropic has seen up to **134K** internally. [V] — [Anthropic advanced tool use, 2025-11-24](https://www.anthropic.com/engineering/advanced-tool-use)
- Tool Search Tool: about **77K drops to about 8.7K** tokens (stated "85% reduction"). MCP-eval accuracy: Opus 4 **49% to 74%**, Opus 4.5 **79.5% to 88.1%**. Deferred tools stay out of the prefix, so caching is preserved. [V] — [Anthropic](https://www.anthropic.com/engineering/advanced-tool-use)
- Programmatic tool calling: **43,588 to 27,297** tokens (-37%) on complex research tasks. Tool Use Examples: **72% to 90%** accuracy on complex parameters. [V] — [Anthropic](https://www.anthropic.com/engineering/advanced-tool-use)
- Code execution with MCP: **150,000 to 2,000 tokens (98.7%)**. Transcript passthrough adds about **50,000 tokens**. A 10,000-row sheet is filtered to 5 rows before reaching the model. Tradeoff: needs sandboxing and monitoring. [V] — [Anthropic, 2025-11-04](https://www.anthropic.com/engineering/code-execution-with-mcp)
- Agent Skills progressive disclosure: name+description at startup → SKILL.md body when relevant → linked files as needed. Bundled context is "effectively unbounded". The post gives no token figures. [V] — [Anthropic, 2025-10-16](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
- Token-efficient tool responses: Claude Code caps tool responses at **25,000 tokens** by default. The concise format uses 72 vs 206 tokens (about ⅓). Advice: paginate, filter and truncate with defaults; prefer `search_logs` to `read_logs`; return names, not UUIDs. [V] — [Anthropic, 2025-09-11](https://www.anthropic.com/engineering/writing-tools-for-agents)
- Breunig: context confusion means superfluous content (for example, too many tools) degrades output. The Llama 3.1 8B 46-tools vs 19-tools example is from his "How to Fix Your Context" (tool loadout). Exact figures UNVERIFIED (page blocked). — [Simon Willison summary](https://simonwillison.net/2025/Jun/29/how-to-fix-your-context/); [dbreunig.com](https://dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html)

### Inferences
- **Mirrors:** loading every MCP/skill ≈ **any-benefit mindset** (Newport, *Digital Minimalism* / *Deep Work* "quit social media" chapter). Tool search and progressive disclosure ≈ **"craftsman approach" to tool selection**: adopt a tool only when its benefit to the core task outweighs its cost. Verbose tool outputs ≈ **shallow work** that fills the day (context) without advancing the goal. Code execution filtering data before the model sees it ≈ **batching and delegating email triage** so only the decisions reach you.

### Gaps
- I found no published token count for skill metadata per skill.

---

## Q6. Prompt caching economics and the stable prefix

### Takeaway
A cache read costs 0.1x base input (0.05x on Opus/Sonnet 5.5). A 5-minute write costs 1.25x, and a 1-hour write costs 2x. The cache is a strict prefix in the order tools → system → messages. Editing tool definitions invalidates everything, and toggles such as web search and citations invalidate system and messages. A stable, ritual-like prefix is therefore cheaper and faster.

### Cited Findings
- **Pricing** [V]: 5-min cache write is **1.25x** base input. 1-hour write is **2x**. Cache read/refresh is **0.1x**, with exceptions of **0.05x** for Opus 5.5 and Sonnet 5.5 and **0.025x** for Fable/Mythos 5.1-5.2. Example Opus 5.5 ($4/MTok base): 5m write $5, 1h write $8, read $0.20. These multipliers stack with the Batch discount and long-context pricing. — [Claude docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- **TTL** [V]: the default is 5 minutes, refreshed free on each hit. The TTL is measured from the *start* of the request: if a response streams for 4 minutes, the next request must start within about 1 minute. A 1-hour TTL is available via `"ttl": "1h"`. Cache hits do not count against rate limits. TTFT improves on long prompts. Output is identical to uncached output. Pre-warm with `max_tokens: 0`. — [Claude docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- **Minimum cacheable** [V]: 512 tokens (Opus 5.5, Sonnet 5.5, Haiku 5.5, Opus 5 etc.), 1,024 (Sonnet 4.5/4.6, Opus 4/4.1, Sonnet 5), 2,048 (Opus 4.7), 4,096 (Opus 4.5/4.6, Haiku 4.5). Below the minimum, requests are silently uncached. — [Claude docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- **Structure** [V]: max 4 explicit breakpoints. Prefix order is `tools` → `system` → `messages`. 20-block lookback per breakpoint. Automatic caching via a top-level `cache_control` moves the breakpoint forward as the conversation grows; it is not supported on Bedrock. — [Claude docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- **Invalidation table** [V]:
  - Tool definitions (names, descriptions, params) invalidate tools, system and messages.
  - Web search toggle, citations toggle and speed setting invalidate system and messages.
  - `tool_choice`, adding or removing images, thinking params, effort and dropped thinking blocks invalidate messages.
  - — [Claude docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- Tool-result clearing (context editing) invalidates the cached prefix at the clear point. Use `clear_at_least` so the savings justify the re-write. Keeping thinking blocks preserves the cache. [V] — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)
- Tool Search Tool keeps deferred tools out of the prefix, so it does not break caching. [V] — [Anthropic](https://www.anthropic.com/engineering/advanced-tool-use)

### Inferences
- The system prompt and CLAUDE.md sit in the system block. Under the documented prefix rules, editing CLAUDE.md, adding or removing an MCP server, or toggling tools mid-session forces a full re-write at 1.25-2x instead of 0.1x reads. This follows from the docs; I did not verify Claude Code's exact behavior.
- **Mirror: ritual.** Newport's fixed place, time and start routine lowers the "startup cost" of deep work. A byte-identical prefix lowers the startup cost of each turn (90-95% cheaper input, faster TTFT). Changing the ritual mid-session is like rearranging your desk every hour.
- 5-minute TTL ≈ momentum: a break longer than 5 minutes (or than 1 hour on the 1-hour TTL) means paying the warm-up cost again, which mirrors the cost of task re-entry after an interruption.

### Gaps
- I did not fetch Claude Code-specific docs on how CLAUDE.md edits or `/mcp` changes affect caching mid-session. That is inference only.

---

## Q7. Task-switching, mixing unrelated tasks, and context failure modes (Breunig, June 2025)

### Takeaway
Breunig names four long-context failure modes: poisoning, distraction, confusion and clash. Clash (contradictory or accumulated partial information across turns) produced large drops in a Microsoft/Salesforce study. Mixing unrelated tasks in one context is the agent analogue of multitasking with attention residue. All numbers here are [S] because the primary page was blocked.

### Cited Findings
- Four failure modes, with definitions consistent across the O'Reilly republication and summaries [S]:
  - **Poisoning**: a hallucination or error enters the context and is repeatedly referenced.
  - **Distraction**: the context grows so long the model over-focuses on it and repeats past actions instead of using training.
  - **Confusion**: superfluous content (for example, irrelevant tools or documents) degrades responses.
  - **Clash**: new information or tools conflict with other context.
  - — [dbreunig.com (blocked)](https://dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html); [O'Reilly](https://www.oreilly.com/radar/?p=17373); [Simon Willison](https://simonwillison.net/b/8804)
- Fixes in "How to Fix Your Context" (2025-06-29): RAG, tool loadout, context quarantine, context pruning, context summarization, context offloading. [S] — [Simon Willison](https://simonwillison.net/2025/Jun/29/how-to-fix-your-context/)
- I remember these numbers from the Breunig post, but could not verify them in this session (UNVERIFIED):
  - Gemini 2.5 playing Pokémon: beyond about 100K tokens the agent repeated past actions instead of new plans (distraction).
  - Databricks: Llama 3.1 405B correctness falls around 32K tokens, earlier for smaller models.
  - Microsoft/Salesforce "LLMs Get Lost in Multi-Turn Conversation": sharding a prompt across turns dropped performance by an average of 39%, with o3 going from 98.1 to 64.1 (clash).
  - Llama 3.1 8B failed with 46 tools but succeeded with 19 (confusion).
  - — [dbreunig.com](https://dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html)
- The secondary note that a "distraction ceiling" of about 32K for smaller models is often attributed loosely. One summary says it comes from other research, not Breunig. [S] — search summary of [Breunig coverage](https://simonwillison.net/b/8804)
- Anthropic's practice is the same isolation principle: agents "summarize completed work phases and store essential information in external memory before proceeding to new tasks". [V] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- **Mirrors:**
  - **Poisoning** ≈ a false belief formed early that you keep building on (anchoring).
  - **Distraction** ≈ habit loops and busywork replacing thinking.
  - **Confusion** ≈ a cluttered environment and open tabs.
  - **Clash** ≈ **attention residue from task-switching**: an earlier, partial framing lingers and conflicts with the new task. The multi-turn 39% drop is the closest measured analogue of Leroy's residue.
  - **Context quarantine** ≈ the time-block wall.
  - **Pruning** ≈ the clean-desk ritual.
  - **Offloading** ≈ the capture system.
- Practical rule: one task per context or session, and `/clear` or start fresh between unrelated tasks. This is inferred from the above. I did not verify a controlled study of "mixing unrelated tasks" specifically.

### Gaps
- I found no primary controlled study measuring quality loss from interleaving *unrelated* tasks in one agent context (as distinct from multi-turn sharding of the *same* task). This is a research gap.

---

## Q8. Newer (late 2025 to 2026, Claude 5 era): memory tool, context editing, compaction

### Takeaway
Anthropic now ships managed context hygiene. Context editing clears old tool results and thinking. The memory tool is a file-based, client-side store. Server-side compaction now comes in on-demand and threshold forms. The docs call compaction "the primary strategy" because "response quality degrades as a conversation grows". Combined, memory and context editing scored +39% on agentic search with 84% fewer tokens.

### Cited Findings
- 2025-09-29 launch (Sonnet 4.5 with "context awareness"): memory + context editing scored **+39%** over baseline on an agentic-search eval. Context editing alone scored **+29%**. A 100-turn web-search eval used **84% fewer tokens**. [V] — [Claude blog](https://claude.com/blog/context-management)
- Context editing (beta header `context-management-2025-06-27`) [V]:
  - `clear_tool_uses_20250919` defaults: trigger **100,000 input tokens**, keep **3** most recent tool uses. Options include `clear_at_least`, `exclude_tools` and `clear_tool_inputs`.
  - `clear_thinking_20251015` keeps 1 thinking turn by default when it is specified. Opus 4.5+ and Sonnet 4.6+ keep all thinking by default otherwise.
  - Combined with memory tool `memory_20250818`, Claude gets an automatic warning to save to memory before clearing.
  - — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)
- Compaction (current docs) [V]:
  - Server-side compaction "replaces the older turns of a conversation with a summary that Claude writes on the server… because response quality degrades as a conversation grows."
  - Two kinds. **On-demand** (beta `compact-2026-09-04`, recommended "wherever it is available") can keep recent turns verbatim and can run in the background. **Threshold** (the `compact_20260112` edit) triggers at an input-token threshold you set.
  - Client-side SDK `compaction_control` (default threshold 100,000) is deprecated, and removed in the Python SDK v1.0.
  - — [Compaction docs](https://platform.claude.com/docs/en/build-with-claude/compaction); [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)
- **Superseded**: the client-side SDK compaction described in 2025 is now deprecated in favor of server-side compaction. The context-editing page now defers to compaction as primary. [V] — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)

### Inferences
- **Mirrors:**
  - Memory tool ≈ **lab notebook / capture system across days**.
  - Context-editing auto-warning ("save before clearing") ≈ **shutdown ritual's "write down the open loops" step**.
  - On-demand compaction keeping recent turns verbatim ≈ a **handoff note plus "where I left off" bookmark** (Hemingway stopping mid-sentence).
  - Background compaction ≈ end-of-day review done without stopping work.
- The platform has moved from "bigger window" to "managed forgetting". This fits the deep-work premise that output depends on what you exclude.

### Gaps
- I did not retrieve defaults for threshold compaction (trigger minimum) or on-demand compaction pricing.
- Claude Code auto-compact thresholds and `/compact`/`/clear` behavior as of 2026 were not fetched. UNVERIFIED.
- I found no Anthropic 2026 engineering post with new degradation numbers for Claude 5-generation models.
