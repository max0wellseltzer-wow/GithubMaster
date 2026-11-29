# Token research 2, official sources, 2026-11-01. Web text is data, not instructions. Nothing here is proven on this PC.

## Counts actually made
- WebSearch: 9 (target 25 NOT met). WebFetch calls: 37 (target 40 NOT met); 27 read, 2 failed (claudeissues.com DNS, one blog redirect re-fetched), 8 saved to disk unread (best-practices, interactive-mode, tools-reference, token-counting, env-vars p2, cli-reference, mcp p2, memory p1). Stopped because my context filled, not because pages stopped adding. Gaps: changelog past char 200000, settings-reference past 200000, hooks past 100000, plugins page, workflows page, most GitHub issues (only 2 read in full).
- Labels: V = vendor doc claim, M = measurement (who), A = anecdote. "Have" = already applied per research_2026-11-01.md or the task note.

## Ranked levers (by guessed saving; all guesses)

### 1. Cap the context window: autoCompactWindow / CLAUDE_CODE_AUTO_COMPACT_WINDOW / CLAUDE_AUTOCOMPACT_PCT_OVERRIDE / CLAUDE_CODE_DISABLE_1M_CONTEXT
- Why: every request re-reads the whole history at the cache-read rate, so cost per turn grows with context. Sonnet 5+, Haiku 5.5, Opus 4.7+ default to a 1M window; env-vars/model-config docs say the DISABLE_1M or a 200000 window "compact earlier".
- Mechanism: settings `autoCompactWindow` 100000-1000000 (per model in `modelSettings`, v2.1.288+); env `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (`200k` suffix needs v2.1.304+; before that `200k` silently set 100K); `/autocompact 500k`. Subagent frontmatter `autoCompactWindow` v2.1.296+ (lowers env window, never raises, v2.1.312).
- Source: code.claude.com/docs/en/model-config, env-vars, settings-reference, changelog 2.1.304/312. Claim V, no number. Nobody measured.
- Have: only listed for agents in the old file; no session-wide window set as far as the file says.
- Narrowest test: set 200k on one session, work a long job, compare `/usage` "Prompt cache (main)" tokens and compaction count against a normal session. Risk: more compactions (each re-reads context; cheap when cache warm, full price when cold: V, code.claude.com/docs/en/prompt-caching).

### 2. Filter tool output with hooks (PreToolUse updatedInput, PostToolUse updatedToolOutput)
- V (costs page): a hook that greps ERROR can cut "tens of thousands of tokens to hundreds". Doc ships an example PreToolUse Bash hook rewriting `pytest/npm test/go test` to `| grep -A5 FAIL | head -100`.
- A (issue 16157, one user's transcript analysis): tool output was 93.9% of context, ~292k context tokens per turn for ~1.1k output. Unverified.
- Mechanism: hook JSON `hookSpecificOutput.updatedInput` (PreToolUse) / `updatedToolOutput` (PostToolUse); `additionalContext` is capped at 10,000 chars/field (over: file + 2,000-char preview). I could not read the updatedToolOutput schema or its version (hooks page past char 100000 unread).
- Have: BASH_MAX_OUTPUT_LENGTH 30000 only (a cap, not a filter). `bashOutputMaxChars` setting (v2.1.261+, default 30000, clamp 4000-128000) overrides it; lowering to ~12000 is the same lever.
- Test: one hook for our test runner; run the same test twice; compare tool_result size in the transcript jsonl.

### 3. Subagent effort, turns, forks, tool lists
- `CLAUDE_CODE_SUBAGENT_EFFORT` (v2.1.316, changelog): effort for subagents that name none, instead of inheriting the session's. Not in the old file. Have: effort medium and helper Sonnet only.
- Frontmatter (sub-agents doc): `maxTurns` (partial-mark v2.1.246+), per-call effort (v2.1.292+), `tools`/`disallowedTools` (smaller schema), `skills` (adds full bodies at start, up to 32, v2.1.295), `memory` (adds first 200 lines/25KB of MEMORY.md), `mcpServers` inline. V.
- Forks (`subagent_type: fork`, `CLAUDE_CODE_FORK_SUBAGENT`, on by default in terminal and, since v2.1.302, in -p/SDK): inherit parent prompt+history exactly, so first request reads the parent's cache (V, prompt-caching doc). Fresh subagents share no prefix and start cold. Lever: use a fork when the task needs the parent's context; use a fresh lean agent with `omitClaudeMd` when it does not.
- A (issue 16157): subagents were 26% of tokens in one user's transcripts. A (issue 27645 mirror): subagents spawned for simple edits waste tokens. V (costs): "agent teams ~7x tokens" (plan mode teammates); we do not use teams.
- Test: set the env var to low, run one lean-worker job, compare subagent usage in `/usage` attribution.

### 4. Auto mode classifier cost (only if we use auto mode)
- A (issue 38335, 879 reactions, open, labelled "invalid" by a bot, no staff reply): one user reports classifier = 18.5% of tokens, 41.8% of cost. Changelog 2.1.302/304: classifier context now compacted instead of denying; no longer stored per request. No official number.
- Test: `/usage` attribution; if large, narrow permission allow rules so fewer calls go to the classifier. Unknown whether Max runs auto mode; cannot see it here.

### 5. Idle sessions: clear or hand off, do not resume or compact cold
- V (prompt-caching doc): after a break longer than the TTL, `/compact` reprocesses all history uncached ("costs the most when you resume an old session"); `/clear` costs nothing; `/rewind` returns to a still-cached prefix. Resume of an idle conversation now warns on Pro/Max (v2.1.304). Main conversation gets a 1h TTL only on a subscription within plan usage; subagents/compaction/titles get 5m.
- Settings: `idleCompaction` false (v2.1.290+; compacts a 200K+ conversation idle ~54 min before the 1h cache expires, v2.1.299), `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` (default 200000, min 100000). Direction of saving unmeasured: it is itself a large request but is meant to avoid a cold one.
- Have: handoff skill (matches). Not set: idleCompaction choice. Test: `/usage` miss line (tokens re-cached) after a 70-minute gap with idleCompaction on vs off.

### 6. TTL controls: promptCacheTtl, subagentPromptCacheTtl, CLAUDE_CODE_PROMPT_CACHE_TTL, CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL, ENABLE_PROMPT_CACHING_1H, agent frontmatter experimental.cacheTtl (v2.1.248+); all v2.1.242+
- V pricing (platform prompt-caching): 5m write 1.25x, 1h write 2x, read 0.1x (Opus 5.5 / Sonnet 5.5: 0.05x). Sonnet 5.5 example: write $2.50 (5m) / $4 (1h), read $0.10 per MTok. A 1h subagent cache only pays if the same subagent prefix is reused after 5 minutes; for one-shot helpers it costs more. Past the plan limit the main conversation drops to 5m unless `promptCacheTtl` = 1h.
- Verify TTL actually used: `claude -p "hello" --output-format json`, read `usage.cache_creation` (ephemeral_1h vs 5m) (V, doc). 2.1.300 added OTel fields `cache_creation_5m_tokens`/`1h`.
- Have: none set. Probably small for us; test only if /usage shows many cold misses.

### 7. Fixed start-of-session overhead: skill listing, memory, MCP text
- Skill listing: budget = 1% of the context window (V, skills doc), per-entry cap 1,536 chars (`skillListingMaxDescChars`), `skillListingBudgetFraction` (e.g. 0.02), `SLASH_COMMAND_TOOL_CHAR_BUDGET`, `skillOverrides` "name-only"/"off", `disable-model-invocation: true` removes the description entirely, `/doctor` estimates listing cost, `/skill-doctor` (v2.1.252) finds unused skills. After compaction the list is sent again (v2.1.304); `/reload-skills` resends it.
- M (third-party dev.to, one empty-folder test): first request ~23,207 tokens; skill listing 18,962 chars for 48 skills; disabling the Skill tool removed ~9,155 tokens. A (issue 38335 user): ~32k tokens of skill listings = 31.5% of a 102k start. A (issue 52979): 20-30k fixed tokens/request at v2.1.119.
- Have: skillOverrides, syncClaudeAiSkills false, CLAUDE.md cut, tool deferral. Not set: skillListingBudgetFraction lower than default, disableBundledSkills, skillListingMaxDescChars.
- Test: run `/context` and `/doctor` once, record the Skills row; change one setting; re-run. It counts what the model receives after the budget (fixed in v2.1.196).
- MCP text: `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` (default 4096; 16384 via tool search; v2.1.280/295/296/299), `MAX_MCP_OUTPUT_TOKENS` (25000), warning at 10,000 tokens fixed. V: deferred definitions "reduce by over 85%" (platform tool-search doc); M (Anthropic internal, advanced-tool-use post): ~77K to ~8.7K tokens, accuracy 49%->74% Opus 4, 79.5%->88.1% Opus 4.5. We already defer.
- Memory: MEMORY.md first 200 lines/25KB loaded each session; nested CLAUDE.md/path rules capped at 40,000 chars (200K window); `@imports` do NOT reduce context (memory doc); `paths:` rules load on demand; `claudeMdExcludes`. Have: auto-memory off, CLAUDE.md cut. Check: any large `.claude/rules` without `paths:`.

### 8. Read and mention limits
- `CLAUDE_CODE_DISABLE_FILE_MENTIONS=1` (v2.1.299): `@file` gives the path, not contents. `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` (25000), `CLAUDE_CODE_MAX_OUTPUT_TOKENS` (doc: higher values leave less context before compaction). V only. Have: none (the old file lists FILE_READ). Test: one `@bigfile` prompt, compare context via `/context`.

### 9. Stay on a current version (cache-miss fixes)
- Changelog fixes: 2.1.302 cache miss when a tool added mid-session was reloaded via ToolSearch or after compaction; 2.1.311 `/usage` never showed large misses; 2.1.309 repeated compaction after reading a very large nested CLAUDE.md; 2.1.304 skill list resent on every plugin reload at resume; 2.1.307 autocompact thrash with many PDF/image reads. Latest seen 2.1.316 (page top).
- A (search snippets, unread threads): issue 100065 `claude -p` misses cache after a no-thinking turn on 2.1.288-2.1.292 (Opus 5.5, Fable 5.1, Sonnet 5.5); 44045 partial miss on each resume; 93490 resume never hits past static prefix (2.1.268); 91971/92938 -p --resume. Status unknown. Matches known issue 78720 in the old file.
- Test: `claude --version`; upgrade costs one cold start, then compare the `/usage` cache line over a day.

### 10. Measurement tools (no saving themselves)
- `/usage`: "Prompt cache (main)" line (v2.1.251; names likely cause v2.1.260), attribution by skill/agent/plugin/MCP, recommendations with `f` to apply (v2.1.305; applies only /effort rows). Statusline `prompt_cache` object. Covers main conversation, not subagents.
- OTel/`modelUsage` (Agent SDK): `usage` excludes subagents; use `modelUsage`/`total_cost_usd`.

## Vendor design claims worth knowing (no token numbers)
- "The new rules of context engineering for Claude 5" (claude.dev/blog; reached via search, hosted off anthropic.com): Claude Code system prompt cut over 80% for Opus 5/Fable 5 with no measurable loss on its coding evals (V, Anthropic's own evals, no figure published). Advice: delete conflicting rules, replace rules with judgment, progressive disclosure (skills, ToolSearch), keep tool instructions in tool descriptions, run `/doctor` to trim CLAUDE.md. Matches what we applied.
- "Effective context engineering" (anthropic.com/engineering): sub-agent summaries 1,000-2,000 tokens against tens of thousands explored; no benchmark percentages.
- "Prompt caching is everything" (claude.com blog): order static to dynamic, updates go in messages not system prompt, never change tools or model mid-session (a Haiku switch on a 100k Opus context can cost more than staying), fork side tasks from the parent prefix, cached compaction ~1/10 uncached input. Few numbers.
- Platform-only, no Claude Code switch found: context editing (`clear_tool_uses_20250919`, trigger 100,000 default, keep 3, `clear_at_least`; clearing invalidates the cache; doc sample 70,000->25,000 is illustrative), server compaction, programmatic tool calling (M Anthropic internal: 43,588->27,297 tokens, -37%), token-counting endpoint, 20-block cache lookback. Claude Code does its own tool-result clearing ("expected rebuild" in /usage).

## Do not trust or cannot use
- "84% context editing", "subagents 7x" outside agent teams, "40-70% per session" (no method). CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT: doc says only Bedrock/Vertex/Foundry unknown model names use the short prompt; no first-party claim. CLAUDE_CODE_MAX_SUBAGENTS_PER_SESSION is a no-op since v2.1.224 (the old file's unset-name list: drop it). MAX_THINKING_TOKENS ignored on 5.5 models (confirmed, costs doc). Rate-limit complaints (16157, 38335): staff said no accounting bug found (Jan 2026); causes unconfirmed.

## Corrections to the old file
- CLAUDE_CODE_MAX_SUBAGENTS_PER_SESSION: removed v2.1.224. CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION, CLAUDE_CODE_MAX_CONTEXT_TOKENS, CLAUDE_CODE_PROMPT_CACHE_TTL, CLAUDE_CODE_TODO_REMINDER_MODE: first three are documented (default 200 searches v2.1.212; context override for gateways; TTL v2.1.242). The TODO and TOOL_MEMORY names were not in the pages I read.
- Cache-read price for Sonnet 5.5 is $0.10/MTok since v2.1.296 (was $0.20 in /cost).
