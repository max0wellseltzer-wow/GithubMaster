# Research 1: Anthropic primary sources on Claude Code token use (dated 2026-10-31)

Convention: READ = page fetched and read; SNIPPET = search result only. Raw page copies are in scratchpad\raw\ (settings-reference.md, env-vars.md, model-config.md, changelog.md, etc.).

## 0. Sources read (READ)
- https://code.claude.com/docs/en/costs (READ)
- https://code.claude.com/docs/en/prompt-caching (READ, full)
- https://code.claude.com/docs/en/context-window (READ)
- https://code.claude.com/docs/en/model-config (READ, 100k of 130k chars + grep of rest)
- https://code.claude.com/docs/en/settings-reference (READ the entries below; 440k chars, grepped by key)
- https://code.claude.com/docs/en/env-vars (READ, all 187k chars via grep + first 100k summary)
- https://code.claude.com/docs/en/cli-reference (READ flag rows by grep)
- https://code.claude.com/docs/en/changelog (== GitHub CHANGELOG.md; READ, filtered May 1 - Oct 31 2026 for token/cache/compact/effort/usage)
- https://code.claude.com/docs/en/hooks, statusline, mcp, memory, interactive-mode, skills (READ by grep)
- https://platform.claude.com/docs/en/build-with-claude/prompt-caching (READ first 100k of 166k chars)
- https://platform.claude.com/docs/en/about-claude/pricing (READ)
- https://platform.claude.com/docs/en/api/rate-limits (READ)
- https://platform.claude.com/docs/en/build-with-claude/context-editing (READ)
- https://platform.claude.com/docs/en/build-with-claude/compaction (READ overview only)
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool (READ)
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool (READ)
- https://platform.claude.com/docs/en/models/opus-5-5/whats-new-opus-5-5 (READ)
- https://platform.claude.com/docs/en/release-notes/overview (READ first 100k chars)
- https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence (READ first 100k)
- https://www.anthropic.com/news/higher-limits-spacex (READ)
- https://support.claude.com/en/articles/11145838 , 11647753 , 9797557 (READ)
- Blog "Lessons from building Claude Code: Prompt caching is everything", Thariq Shihipar, Apr 30 2026. Original URL claude.com/blog/... 308-redirects to claude.dev/blog/...; I read the claude.dev copy (READ). The host differs, so authenticity of the copy is not verified by me.
- https://github.com/anthropics/claude-code/issues/104750 (READ; user report, retracted by author, no staff reply)
- NOT read: platform effort page (preview only, 53k saved), compaction-on-demand / compaction-threshold subpages, "Effective context engineering" blog.

## 1. Settings, env vars, flags that change token use (current as of CC 2.1.316, 2026-10-31)

### Context / compaction
- `autoCompactWindow` (100000-1000000; settings, any file). Default unset = tuned per model. `/autocompact <n>` now saves PER MODEL under `modelSettings.<model>.autoCompactWindow` and that value WINS over top-level `autoCompactWindow` in the same file (v2.1.288, Oct 2 2026). `--autocompact` flag > setting; env `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (accepts 200k / 1M since v2.1.304) beats all. A subagent's own `autoCompactWindow` frontmatter (v2.1.296) can only LOWER it (v2.1.312). Source: model-config "Set the auto-compact window". (READ)
- Default threshold for native-1M models (Opus 4.7+, Sonnet 5+, Haiku 5.5, Fable): about 967K of 1M, i.e. a buffer of roughly 33K (v2.1.247, v2.1.260). By arithmetic, a 150k window compacts near 117k, which matches the user's observed 116k. The buffer size is not published as such; this is my inference. (READ)
- `autoCompactEnabled`, `DISABLE_AUTO_COMPACT` (auto off + idle off, manual /compact stays), `DISABLE_COMPACT` (all compaction; v2.1.311: in settings files it can only turn compaction OFF, not on).
- Idle compaction: `idleCompaction` (default true), `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` default 200000 (floor 100000). Needs 1h TTL conversation, context >= threshold, ~1h idle (terminal: compacts at ~54 min, before the 1h cache expires). The user's 116k contexts never reach the 200k default, so it never fires unless MIN_TOKENS is set to 100000. (READ settings-reference, changelog 2.1.299)
- `CLAUDE_CODE_MAX_CONTEXT_TOKENS`, `CLAUDE_CODE_DISABLE_1M_CONTEXT` (holds native-1M models to 200K), `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` (default 25000 per file read).
- `CLAUDE_CODE_MAX_OUTPUT_TOKENS`: "Higher values shrink the room left before auto-compaction". Effort doc advice: max_tokens 64000 for agentic work; lowering it does not make the model economize, cut-off turns are still billed (optimizing-for-cost page).
- PreCompact hook output is cut at 10,000 chars (v2.1.314). Hook additionalContext/stdout capped at 10,000 chars, overflow saved to a file with a 2,000 char preview. Per-tool-call hook notes capped at 2,000 chars. (hooks.md READ)
- Output limits: `BASH_MAX_OUTPUT_LENGTH` (default 30000, max 150000) is IGNORED if `bashOutputMaxChars` (4000-128000, v2.1.261) is set. `MAX_MCP_OUTPUT_TOKENS` default 25000, warning at 10k; MCP text >50,000 chars from tools without `anthropic/maxResultSizeChars` is saved to a file. `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` default 4096 (16384 for deferred). `MCP_TOOL_TIMEOUT`, `MCP_TIMEOUT`(30s startup).

### Thinking / effort
- Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable: thinking CANNOT be turned off (MAX_THINKING_TOKENS=0, CLAUDE_CODE_DISABLE_THINKING, alwaysThinkingEnabled=false and Alt+T have no effect). All adaptive; `MAX_THINKING_TOKENS` nonzero is ignored on adaptive models. Only the effort level controls depth. (costs, env-vars, model-config READ)
- Default effort: `medium` on Opus 5.5 / Sonnet 5.5 / Haiku 5.5; `high` on most others; Opus 4.7 `xhigh`. Levels low, medium, high, xhigh, max. Resolution order (first wins): `CLAUDE_CODE_EFFORT_LEVEL` > session pick (/effort, /model) > `--effort` > saved `modelSettings`/`effortLevel` > model default. Top-level `effortLevel` is IGNORED on Opus 5.5 and later: use `modelSettings.<model>.effortLevel`. `maxEffortLevel` caps (v2.1.267). `CLAUDE_CODE_EFFORT_LEVEL=auto|unset` sends no effort. (settings-reference READ)
- Opus 5.5 "tends to think more per turn than Opus 5 at the same effort, most at xhigh and max". (whats-new-opus-5-5 READ, 2026-09-22)
- `ultrathink` keyword in a prompt runs that turn at xhigh (v2.1.311, Oct 26; Oct 31 v2.1.316 adds `CLAUDE_CODE_DISABLE_ULTRATHINK` to switch the keyword off). Ultracode is a separate toggle that orchestrates dynamic workflows (more agents = more tokens); `/usage` now warns about max effort, workflows, always-on context, large tool results (v2.1.299).
- Subagents: `CLAUDE_CODE_SUBAGENT_MODEL` (+ `_FORCE`=1), NEW `CLAUDE_CODE_SUBAGENT_EFFORT` (v2.1.316, 2026-10-31: effort for subagents when nothing else names one, instead of inheriting the session's), Agent tool `effort` parameter (v2.1.292), subagent frontmatter `effort`, `model`, `autoCompactWindow`, `experimental.cacheTtl`. Explore/Plan built-ins can be switched off with `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1`. `CLAUDE_CODE_FORK_SUBAGENT` default on (forks inherit parent prefix and cache). (env-vars, changelog READ)

### System prompt / startup content
- `--bare` / `CLAUDE_CODE_SIMPLE=1`: no hooks, skills, plugins, subagents, MCP, auto memory, CLAUDE.md; only Bash/Read/Edit; needs ANTHROPIC_API_KEY (no OAuth), so NOT usable on a subscription. `--safe-mode` disables customizations but keeps auth. `--disable-slash-commands` (no skills/commands). `--tools "..."` restricts built-ins; `--disallowedTools Edit` (bare name) removes the tool from context. `--strict-mcp-config`, `--setting-sources`. (cli-reference READ)
- `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT`: shorter prompt with abbreviated tool descriptions; unset = newer models (Opus 4.8+/5.x) already use the shorter one; `0` forces the full prompt. (env-vars READ)
- `--exclude-dynamic-system-prompt-sections`: moves per-user context (auto memory path) into the first user message for cross-machine cache sharing; ONLY with default system prompt, documented for `-p`. No benefit for one user on one machine. (cli-reference READ)
- `includeGitInstructions:false` / `CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS` removes commit/PR instructions in the Bash tool description AND the git status snapshot. `attribution:false` (v2.1.281; or commit/pr "" + sessionUrl false) hides trailers; attribution text now arrives as a conversation note (v2.1.267). `CLAUDE_CODE_ATTRIBUTION_HEADER=0` drops the version/fingerprint block; the doc says it does not affect caching on a direct Anthropic connection. `CLAUDE_CODE_DISABLE_CFC_PROMPT` (Chrome section), `CLAUDE_CODE_DISABLE_BUNDLED_SKILLS`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY`/`autoMemoryEnabled:false`, `CLAUDE_CODE_DISABLE_CLAUDE_MDS`, `claudeMdExcludes`.
- MEMORY.md: only first 200 lines or 25KB loaded each session. CLAUDE.md target < 200 lines.
- Skill listing: capped at `skillListingBudgetFraction` default 0.01 = 1% of the context window; `skillListingMaxDescChars` default 1536; `SLASH_COMMAND_TOOL_CHAR_BUDGET` fixed override. With a 1M-window model, 1% = ~10k tokens ceiling regardless of autoCompactWindow (my inference: the doc says "share of the context window"). `/doctor` shows listing cost; `/skill-doctor` (v2.1.261) shows unused skills and context cost. After compaction the skill list is re-sent (v2.1.304).
- Tool search: MCP tool definitions deferred by default; `ENABLE_TOOL_SEARCH` unset/true = defer, `auto` = on at 10% of window, `auto:N`, `false` = load upfront. `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1` removes defer_loading and tool search (and makes effort changes bust the cache). API doc: tool search cuts ~55k of definitions by >85%; deferral keeps the cache prefix intact. (mcp.md, tool-search-tool READ)
- Background token spenders (all optional): `promptSuggestionEnabled` / `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false` (a request after every reply, mostly cache reads), `awaySummaryEnabled:false` / session recap (generated after 3+ min away, capped 400 chars), `CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1` (skips the title request), `/loop` and scheduled tasks (fire while idle with full context), cross-session messages (`crossSessionInbound:"hold"`), goal check-ins (`CLAUDE_CODE_GOAL_CHECKIN_MINUTES=0`), `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`. (costs READ)
- Statusline: runs locally (no tokens). It can read `context_window`, `prompt_cache` {hit_ratio, misses, ttl, expires_at, recache_tokens_if_cold, last_miss_cause} and `rate_limits.five_hour/seven_day.used_percentage` (subscribers only, after first API response). This lets you measure plan-percent per request empirically. (statusline.md READ)
- Commands: `/context` (live breakdown + suggestions), `/usage` (Session block; "Prompt cache (main)" line; plan breakdown by skills/subagents/plugins/MCP, loops, recommendations, press d/w, f to fix), `/cost`, `/insights`, `/rewind` -> Summarize from here / up to here, `/compact <focus>`, `/clear`, `/recap`, `/autocompact`, `/effort`, `/fast`, `/advisor`, `/skill-doctor`, `/doctor`. `/claude-api cost-optimize` skill (v2.1.247).

## 2. Prompt caching rules

### API (platform docs, READ)
- Prefix order tools -> system -> messages. Up to 4 breakpoints; automatic caching (top-level cache_control) uses one slot. Writes only at breakpoints. Reads look back up to 20 block positions. Hit needs byte-identical prefix.
- TTL: 5m write 1.25x, 1h write 2x, read 0.1x base; Opus 5.5 and Sonnet 5.5 read 0.05x; Fable 5.1 / Mythos 5.1 read 0.025x. 5m TTL refreshed free on each hit; lifetime measured from START of request. 1h entries must come before 5m entries.
- Minimums: 512 tokens for Opus 5.5, Opus 5, Sonnet 5.5, Haiku 5.5, Fable 5/5.1; 1024 for Opus 4.8, Sonnet 5, Sonnet 4.6/4.5; 2048 Opus 4.7; 4096 Opus 4.6/4.5, Haiku 4.5.
- Invalidation levels: tool definitions invalidate everything; system change, web search/citations toggle, speed (fast) invalidate system+messages; tool_choice and image presence invalidate messages; thinking config and output_config.effort invalidate messages (on some models also tools/system); on Claude 5.1+ a dropped thinking block changes the prefix from there on. Opus 4.5+, Sonnet 4.6+, Haiku 5.5 keep prior thinking blocks by default (cache stays valid when user content is added).
- Mid-conversation system messages, per-message effort changes (beta, Sept 1 2026) and turn-scoped system messages do NOT invalidate the cache. Optimizing page: top-level effort or system prompt change mid-conversation "can cost 20 to 50 times more than sending the same change as a mid-conversation message". (release notes, optimizing page READ)
- Cache diagnostics (GA Sept 23 2026): pass `diagnostics.previous_message_id` to get `cache_miss_reason`.
- Healthy agent loops read a median 84% of input from cache; below ~80% something breaks it (optimizing page, Anthropic-internal, directional).
- Rate limits (API only): cache reads do NOT count toward ITPM on all models except retired Haiku 3.5. This is API rate limits, not subscription limits.

### Claude Code behavior (code.claude.com prompt-caching, READ)
- Layers: system prompt + tool defs, then project context (CLAUDE.md, auto memory, unscoped rules; changes at session start / /clear / /compact), then conversation.
- Invalidates: /model switch (each model its own cache; also opusplan toggles, skill/command `model:` frontmatter, auto fallback), effort change on models other than Opus 5.5 / Sonnet 5.5 / Haiku 5.5 / Fable 5.1 with API key or subscription (those keep the cache; Bedrock/Vertex/gateway/`DISABLE_EXPERIMENTAL_BETAS`/HIPAA do not), fast mode on/off, MCP server add/remove or deny rule when tool search is OFF (with tool search on, the first-request tool list is frozen for the whole conversation), compaction (conversation layer only), image batch eviction, CLI upgrade, plugin MCP changes, `/reload-plugins` (warns, `--force`).
- Keeps: editing files, editing CLAUDE.md mid-session (does not apply until /clear, /compact, restart), permission mode, output style (v2.1.251+), skills/commands, /recap, /rewind, forks, /cd.
- TTL: subscription within plan usage: main conversation gets 1h; EVERYTHING ELSE (subagents, workflows, teammates, forks, compaction, session titles) gets 5m unless `subagentPromptCacheTtl`/`CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL` set. Over plan limit (usage credits) the main conversation drops to 5m. `promptCacheTtl` / `CLAUDE_CODE_PROMPT_CACHE_TTL` (5m|1h), `ENABLE_PROMPT_CACHING_1H`, `FORCE_PROMPT_CACHING_5M` (wins). Per-agent `experimental.cacheTtl`. Verify with `claude -p "hello" --output-format json`, `usage.cache_creation.ephemeral_1h_input_tokens`. OTel `api_request` has cache_creation_5m_tokens / _1h_tokens (v2.1.300).
- Cache scope: per machine and directory (system prompt embeds memory paths and cwd announcement); parallel sessions in same dir can share; sequential sessions share only if the startup git-status snapshot matches.
- Resume: resumed conversation keeps the system prompt it started with; rebuilt on first compaction. Cold resume of a big session is one big uncached request; v2.1.304 warns on Pro/Max when resuming would use a noticeable share of the 5-hour limit.
- Compaction cost: the summary request repeats system prompt, tools and history, then appends the summarize instruction; while warm it reads the prefix from cache (blog: summary ~20k tokens, forked call at one tenth of uncached rate). Cold, it re-processes everything uncached. After compaction only the short summary is re-cached.
- Disable: `DISABLE_PROMPT_CACHING[_HAIKU|_SONNET|_OPUS|_FABLE]`.
- `/usage` shows hits, misses (>5% and >= 2000 tokens re-processed) and likely cause (v2.1.260): tools_changed, system_prompt_changed, ttl_expired_5m, likely_server_side.

## 3. Compaction and context internals

### What Claude Code re-adds after compaction (context-window.md, READ)
Re-injected from disk: project-root CLAUDE.md and unscoped rules, auto memory, plan-mode plan, skill descriptions (v2.1.304). Fresh git status. Up to FIVE most recently modified files re-read (files > 5,000 tokens come back as path reference only). Invoked skill bodies re-injected, capped 5,000 tokens each and 25,000 total, oldest dropped first. Path-scoped rules and nested CLAUDE.md are summarized away and reload on demand. SessionStart hooks matching `compact` run and their output is added. Summary request inherits the session's thinking config (v2.1.198). "Compact Instructions" section in CLAUDE.md steers the summary. PreCompact hook output cut at 10k chars.
=> Worst-case re-add budget I can compute from the doc: 5 files x 5k + 25k skills = ~50k tokens, plus CLAUDE.md/memory. With a 150k window that is a large share (inference).

### Microcompact / tool-result clearing
- Claude Code docs mention "clearing of old tool results" only in passing (statusline `expected_rebuilds`, `/usage` "expected rebuild") and as a cache-affecting event. There is NO published setting, env var or threshold for it. The word "microcompact" does not appear in the docs or changelog I grepped. (checked 12 doc pages + 1.15 MB changelog) -> NO PUBLISHED ANSWER.
- Old changelog entry (version/date not captured): "Improved memory usage ... by clearing large tool results after they have been processed" (old changelog entry, memory not tokens).

### API features (platform docs, READ)
- Context editing (beta header `context-management-2025-06-27`): `clear_tool_uses_20250919` (defaults: trigger 100,000 input tokens, keep 3 tool uses, clear_at_least none, exclude_tools, clear_tool_inputs false) and `clear_thinking_20251015`. Tool-result clearing invalidates the cached prefix at the clear point; use `clear_at_least` so a clear is worth the rewrite. Combine with the memory tool. The page does not say Claude Code uses it.
- Compaction API: on-demand (`compact-2026-09-04`, top-level `compaction` param, returns signed compaction block, can run in background, keep recent turns) and threshold compaction. Claude Code docs describe its own client-side summarization request, not this API. Not exposed as a Claude Code setting. -> not usable from Claude Code.
- Memory tool `memory_20250818`: client-side file ops under /memories (view, create, str_replace, insert, delete, rename). API tool for apps you build. Claude Code has its own separate "auto memory" (MEMORY.md); there is no switch that makes Claude Code use the API memory tool. Context editing + memory tool pairing is for API apps.

## 4. Plan limit accounting
- Published: 5-hour window starting at first message; weekly cap across all models; separate weekly Fable limit on Max/Ultra; limits shared across claude.ai, Claude Code, Desktop (support 11145838, 11647753). Factors named: conversation length and complexity, features, model chosen, effort level. "Higher effort uses more tokens." Cached content: Usage-limit-best-practices says project content is cached "so reusing it costs less of your limit" and caches expire (claude.ai wording). No numbers, no message counts, no token budgets published.
- NOT published: whether or at what weight cache reads/writes count toward 5-hour or weekly limits; model weights (Opus vs Sonnet vs Fable); weekly cap sizes. The closest primary statement is the Apr 30 2026 blog: "A high prompt cache hit rate decreases costs and helps us create more generous rate limits for our subscription plans." (implies cheaper accounting for cache hits, no ratio).
- Peak hours: Mar 2026 peak-hour tightening (5-11am PT weekdays) is known only from secondary sources (X posts, SNIPPET). PRIMARY: https://www.anthropic.com/news/higher-limits-spacex (READ): effective May 6 2026 Claude Code 5-hour limits doubled for Pro, Max, Team, seat-based Enterprise, and the peak-hours reduction was removed for Pro/Max Claude Code. Nothing published since on peak/off-peak.
- Claude Code side (code.claude.com/docs/en/costs, READ): usage draws on plan allowance; "Claude Code re-reads that history at the cached token rate, so a one-line question in a session open all day still draws usage for the whole conversation"; `/usage` breaks down by skills/subagents/plugins/MCP and recommends changes for behaviors >= 10% of use; long context and cache misses are named causes. Switching models does not restore access after a session/weekly limit (shared across models); after a model-specific Opus/Sonnet limit message, switching family does.
- Wrap-up allowance: finishing the current step after the 5-hour limit hits counts toward weekly limit (Max: each time).
- Unverified user reports (SNIPPET): several GitHub issues Oct 17-24 2026 claim weekly limits draining faster (#104750 retracted by author after READ; #105240, #106322, #103437, #103376, #102667, #105621 SNIPPET only). No Anthropic staff reply found. #104750 table shows a Max 20x user's cache reads of 12.8 B in the week to Oct 15 never hit the cap: user data, not a published weight.

## 5. Changelog items (last 6 months, May 1 - Oct 31 2026) touching tokens/cache/context/usage
(source: https://code.claude.com/docs/en/changelog, READ via filtered grep; version, date)
- 2.1.316 Oct 31: `CLAUDE_CODE_SUBAGENT_EFFORT`; `CLAUDE_CODE_DISABLE_ULTRATHINK`; fast mode for Opus 4.8 deprecated, removed Nov 30.
- 2.1.314 Oct 30: idle compaction in VS Code/Desktop; PreCompact hook output cut at 10k chars.
- 2.1.312 Oct 27: subagent autoCompactWindow lowers (never raises) env window; usage messages say "5-hour limit".
- 2.1.311 Oct 26: ultrathink = xhigh for the turn on Opus 5.5/Sonnet 5.5/Haiku 5.5/Fable 5.1; DISABLE_COMPACT can only turn off; compaction retries once if no summary; fixed /usage never showing large cache misses; fixed stale MEMORY.md/CLAUDE.md after auto-compaction.
- 2.1.310 Oct 23: fixed compaction after "Prompt is too long" keeping too much dense text.
- 2.1.309 Oct 22: nested CLAUDE.md over the size limit loads only its start (was causing repeated compaction).
- 2.1.306 Oct 21: API error replaced by "prompt too long" and needless compaction with many MCP tools (fixed).
- 2.1.304 Oct 19: resume warning on Pro/Max for share of 5-hour limit; `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200k` previously silently set 100K; skill list re-sent after compaction; fixed /loop 1h wakeups landing just after cache expiry.
- 2.1.302 Oct 16: fixed cache miss when tool re-loaded via ToolSearch or after compaction; Chrome instructions moved for shared cache; `Idle compaction` in /config.
- 2.1.300 Oct 14: OTel cache_creation_5m/1h split.
- 2.1.299 Oct 14: idle compaction (terminal, ~54 min, >=200K); `/usage` warnings for max effort, workflows, always-on context, large tool results.
- 2.1.296 Oct 9: Sonnet 5.5 cache read priced at $0.10/M in cost displays (was $0.20); autoCompactWindow in subagent frontmatter.
- 2.1.293 Oct 7: Haiku 5.5 default Haiku; $0.10/$0.50 (> 100K prompts $0.50/$2.50).
- 2.1.292 Oct 6: Agent tool `effort` parameter.
- 2.1.288 Oct 2: `/autocompact` per model; fixed "Prompt is too long" when last reply reported 0 usage.
- 2.1.287 Oct 1: Opus 5.5 <-> Sonnet 5.5 switching no longer rewrites MCP announcements / drops thinking; large MCP results cheaper.
- 2.1.284 Sep 28: Sonnet 5.5. 2.1.280 Sep 22: Opus 5.5 ($4/$20, $0.20 reads); saved effort level no longer applies to Opus 5.5.
- 2.1.273 Sep 15: context meter/auto-compact counted advisor-tool turns at ~2x, firing at about half the window (fixed).
- 2.1.267 Sep 9: many cache-stability fixes (tool list rewrite on /model, MCP mid-session tools, attribution as note, `-p` to interactive resume).
- 2.1.260 Sep 3: cache-miss likely cause; 1M-model compaction just before limit; Fable 5.1 effort keeps cache.
- 2.1.257 Sep 1: Fable 5.1; screenshot-heavy sessions missing cache every turn after image cap (fixed); advisor-set sessions missing cache on background requests (fixed).
- 2.1.251 Aug 28: `/cost` prompt-cache line; PreModelSwitch hook.
- 2.1.248 Aug 27: `experimental.cacheTtl`; hourly cache miss from OAuth refresh re-rendering tool defs (fixed).
- 2.1.247 Aug 26: Sonnet 5 default window 1M (compact ~967K, was ~934K); `/claude-api cost-optimize`.
- 2.1.243 Aug 25: `promptCacheTtl`, `subagentPromptCacheTtl`; Loops breakdown in /usage.
- 2.1.234 Aug 17: built-in claude-api skill ~200k+ -> ~25k tokens on load; auto-continue at usage limit.
- 2.1.232 Aug 13: fork subagents default.
- 2.1.197 Jun 30: Sonnet 5. 2.1.196 Jun 29: /code-review ~25% fewer tokens.
- 2.1.169 Jun 8: `/cd` keeps cache. 2.1.166 Jun 6: MAX_THINKING_TOKENS=0 disables thinking on thinking-by-default models via API (before Opus 5.5).
- 2.1.129 May 6: fixed 1h TTL silently downgraded to 5m (so before this date a 1h setting may not have applied). 2.1.128 May 4: sub-agent progress summaries missed cache (~3x cache_creation cut). 2.1.139 May 11: `claude plugin details` shows per-session token cost.

## 6. Pricing and tokenizer (pricing page READ, 2026-10-31)
$/MTok: input | 5m write | 1h write | read | output
- Fable 5.1 / Mythos 5.1: 10 | 12.50 | 20 | 0.25 | 50 (read = 0.025x). Fable 5 / Mythos 5: read $1.
- Opus 5.5: 4 | 5 | 8 | 0.20 | 20 (read = 0.05x). Released Sep 22 2026.
- Opus 5 / 4.8 / 4.7 / 4.6 / 4.5: 5 | 6.25 | 10 | 0.50 | 25.
- Sonnet 5.5: 2 | 2.50 | 4 | 0.10 | 10 (read cut from $0.20 on Oct 7 2026). Sonnet 5: 2 | 2.5 | 4 | 0.20 | 10; the intro price became standard, the Sept 1 rise to $3/$15 was cancelled.
- Haiku 5.5: <=100K prompt 0.10 | 0.125 | 0.20 | 0.01 | 0.50; >100K prompt 0.50 | 0.625 | 1 | 0.05 | 2.50.
- 1M context: standard pricing, no premium above 200K, except Haiku 5.5 over 100K. Batch 50% off. Fast mode Opus 5.5: $8/$40.
- Tokenizer: "Claude 4.7 and later models ... newer tokenizer ... approximately 30% more tokens for the same text"; Sonnet 4.6 and earlier use the old one (pricing page). Release notes: Fable 5/Mythos 5 (Jun 9), Sonnet 5 (Jun 30), Haiku 5.5 all ~30% more tokens vs pre-4.7. Opus 5.5 is "4.7 and later" so it uses the new tokenizer; I found no separate Opus 5.5 vs Opus 4.8 tokenizer difference. Anthropic says Opus 5.5 uses fewer tokens per task.
- Effort cost data (Anthropic-internal, directional): Opus 5.5 SWE-bench Pro subset, cost per task low $0.11 (87.4% solved), medium $0.21 (92.8%), high $0.29 (95.3%), xhigh $0.74 (96.7%). Run-at-low and re-run failures at high: ~97% at ~$0.17.
- Back-of-envelope at Opus 5.5 list prices for the user's 16 days (my arithmetic, not published): reads 4,971M x $0.20 = ~$994; writes 119M x $8 (if all 1h) = ~$952; output 17M x $20 = ~$340. Writes are about as big as reads at list price. Average reads per reply = 4,971M / 24,918 = ~199k tokens, well above a 116k compaction point -> check modelSettings/env overrides and subagent traffic (inference).

## 7. Gaps / unverified
- Exact compaction buffer (33k) is inferred from 967K of 1M and the user's 116k/150k observation.
- No published subscription weights for cache read/write, model, effort, or peak. Say so plainly.
- Mar 2026 peak-hour rules, the 72-hour weekly reset gist, and Oct 2026 drain reports are secondary or user claims.
- Blog copy read from claude.dev redirect.
- settings-reference only partially read (440k chars); keys not listed above may exist.
