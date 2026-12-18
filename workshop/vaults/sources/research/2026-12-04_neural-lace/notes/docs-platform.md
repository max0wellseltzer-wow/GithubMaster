# docs-platform: API levers, and whether a Claude Code session can reach them

Reader: docs-platform. Sources read: the platform mirror (58 pages, `docs/platform/`) and the Claude Code mirror (`docs/cc/`, 206 pages). Agent SDK pages are not a separate folder in this mirror. The SDK-facing pages are in `docs/cc/`: `hooks.md`, `sub-agents.md`, `cost-tracking.md`, `sessions.md`, `modifying-system-prompts.md`, `hosting.md`.

NOT IN CONTEXT (not in the mirror, so not claimed):
- `build-with-claude/prompt-engineering/claude-prompting-best-practices` and the "Prompting Claude Opus 5.5" / "Sonnet 5.5" pages. The overview links them but they are not in `docs/platform/`.
- `mid-conversation-system-messages` page (linked, absent).
- Any Claude-4-era best-practices page and any long-context page beyond the one-line pointer in `context-windows.md`.
- Any Claude Code setting that configures API context editing or programmatic tool calling (grep of `docs/cc/` found none).

Measured effects: the docs give almost no measured token numbers. Where a number exists it is listed with its source. Everything else is marked "not measured".

## What exists

| name | model work it replaces or avoids | Claude Code event or command | mechanism (one line) | measured effect (source) | evidence |
|---|---|---|---|---|---|
| MCP tool search | loading every MCP tool schema into context | `ENABLE_TOOL_SEARCH` env (default on for MCP); `ToolSearch` tool | defers MCP tool definitions; only names load at start; Claude searches and loads the needed ones | platform: "typically reduces this by over 85 percent" (a ~55k-token 5-server setup). CC: not measured | tool-search-tool.md, mcp.md, env-vars.md |
| Programmatic tool calling | one model turn per tool call; tool results sitting in context | API only (`allowed_callers`, code execution). No CC doc names it | tool calls made from code in the container; only the final code output reaches context | 75-tool benchmark: billed input tokens down ~38% (no accuracy change). 10–49 tools: 20–40% typical saving. Sequential 1–2-call workflows (tau-bench): cost ~8% more | programmatic-tool-calling.md |
| Context editing: tool-result clearing | old tool results in context | API beta `context-management-2025-06-27`. CC sends `context_management` itself, but no CC setting exposes it (grep) | server clears oldest tool results after trigger; keeps last N tool uses | not measured (response reports `original_input_tokens`; no % given) | context-editing.md, errors.md |
| Context editing: thinking clearing | old thinking blocks | API only | `clear_thinking_20251015`; `keep` controls how many prior turns keep thinking | not measured | context-editing.md |
| Server compaction | summarizing history | API: `compact_20260112` edit (threshold) or `compact-2026-09-04` (on demand). CC: auto-compact, `/compact`, `/autocompact`, `DISABLE_AUTO_COMPACT`, `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`, subagent `autoCompactWindow` | API default trigger 150,000 input tokens (min 50,000). CC `auto` window is 400K on current native 1M models (model-config.md) | not measured | compaction.md, compaction-threshold.md, model-config.md, env-vars.md |
| Memory tool | re-deriving project state across sessions | API only (`/memories` directory, client-side). CC equivalent: CLAUDE.md and auto memory `MEMORY.md` | model views the memory dir first; reads and writes files; client stores data | not measured | memory-tool.md, memory.md |
| Effort | output tokens (text, tool calls, thinking) | `/effort`, `CLAUDE_CODE_EFFORT_LEVEL`, `effortLevel`/`modelSettings`, subagent `effort` frontmatter, API `output_config.effort` | scales every output token; fewer, terser tool calls at low | docs say "Significant token savings with some capability reduction". Not measured | effort.md, model-config.md, commands.md, env-vars.md |
| Thinking budget | thinking tokens | `MAX_THINKING_TOKENS`, `CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING`, `/config` (alwaysThinkingEnabled) | fixed budget vs adaptive; `budget_tokens` deprecated on 4.7+ | not measured | extended-thinking.md, env-vars.md |
| Prompt caching | re-paying input tokens for an unchanged prefix | automatic in CC; `DISABLE_PROMPT_CACHING`, `ENABLE_PROMPT_CACHING_1H` | reads 0.1x base; 5-min write 1.25x; 1-hour write 2x; lookback 20 blocks | multipliers stated; realised savings not measured | prompt-caching.md, env-vars.md |
| Batch API | latency-insensitive bulk work | API only (no CC doc found, grep) | async batch, results within 24 h | 50% of standard price (stated) | batch-processing.md |
| Structured outputs | retries from malformed JSON | API `output_config.format`; CC headless `--output-format json --json-schema` | constrained decoding; schema also injected as a system prompt | "guarantee schema-compliant responses" (stated); injected prompt adds input tokens (amount not given) | structured-outputs.md, headless.md |
| Fine-grained tool streaming | latency to first bytes of a big tool input | API only (`eager_input_streaming`) | no server-side JSON buffering or validation | latency not measured; no token effect; may yield invalid partial JSON | fine-grained-tool-streaming.md |
| PostToolUse `updatedToolOutput` | model reading a large or noisy tool result | CC hook `PostToolUse` (JSON `hookSpecificOutput`) | replaces what Claude sees of a tool result; the tool has already run | not measured | hooks.md |
| PreToolUse `updatedInput` | model arguments that are too broad (e.g. whole-file reads) | CC hook `PreToolUse` | rewrites tool arguments before the call runs | not measured | hooks.md |
| `additionalContext` injection | model searching for state it could be told | `SessionStart` (also matcher `compact`, to re-inject after compaction), `UserPromptSubmit`, `PostToolUse`, `SubagentStart` | inserted as a system reminder at the hook point; cap 10,000 chars | not measured | hooks.md, context-window.md |
| Subagents | main-context tokens for side work | CC `Agent` / subagents; `model`, `effort`, `isolation`, `maxTurns` frontmatter | own context window; only the summary returns | "each subagent spends tokens of its own" (stated); not measured | sub-agents.md |
| Auto memory load cap | loading all memory every session | CC `MEMORY.md` | first 200 lines or 25 KB load at start | stated limit | memory.md |
| `MAX_MCP_OUTPUT_TOKENS` | huge MCP responses | env var | default 25,000 tokens; warning above 10,000 | stated default | env-vars.md |

## Mechanisms worth copying

1. PostToolUse output replacement (the only CC-reachable way to cut what a tool returns before the model reads it).
   - Field: `hookSpecificOutput.updatedToolOutput`. Its table row says it replaces the tool's output before it is sent to Claude (first line of the Evidence block).
   - Shape rule: for built-in tools the value must match the tool's object shape. The doc example for `Bash` is `{"stdout": "...", "stderr": "", "interrupted": false, "isImage": false}`. A wrong shape means Claude gets the original output (hooks.md, warning block).
   - For MCP tools, return a string or an array; `updatedMCPToolOutput` is MCP-only, and `updatedToolOutput` is preferred.
   - Limits: the tool ran already; telemetry records the original output. Use `decision: "block"` only to add a reason, since Claude still sees the original.
2. PreToolUse argument rewrite: `hookSpecificOutput.updatedInput` replaces a tool's arguments before it runs. Caveat: hooks.md line 1726 says `updatedInput` (with `ask` or `defer`) blocks a command "the same way as `"deny"`" in a context I did not identify. Read that table row before using `updatedInput` on Bash.
3. Factual phrasing for injected text. The doc says to write injected text as "factual statements rather than imperative system instructions", because imperative system-style text can trigger prompt-injection defences and be shown to the user instead (hooks.md, "Add context for Claude").
4. Size budget for injected text: `additionalContext`, `systemMessage`, `initialUserMessage` and plain stdout are each capped at 10,000 characters. A longer value is written to a file and Claude gets a 2,000-character preview plus the path (hooks.md, "Add context for Claude").
5. Tag escaping: a `<system-reminder>` or `</system-reminder>` in the string has its `<` replaced by `&lt;`. Several hooks' `additionalContext` values are all delivered.
6. Replay on resume: injected text is saved in the transcript. On `--resume` or `--continue`, past `PostToolUse` and `UserPromptSubmit` injections are replayed, not re-run, so SHAs and timestamps go stale. `SessionStart` runs again on resume with `source` set to `"resume"` (hooks.md).
7. Compaction survival (what a code layer can rely on after `/compact` or auto-compact):
   - Project-root CLAUDE.md and unscoped rules: re-injected from disk.
   - Path-scoped rules and nested CLAUDE.md: summarized away with the rest of history; they reload only when Claude touches their trigger file.
   - Up to five recently modified files that Claude read or edited are re-read. Files over 5,000 tokens come back as a path reference.
   - Skill bodies: capped at 5,000 tokens each and 25,000 total; oldest dropped first; truncation keeps the start of `SKILL.md`.
   - Hook injections added earlier: summarized away. `SessionStart` hooks with matcher `compact` run again and their output is added (context-window.md table).
   Consequence: a lace core that must survive compaction belongs in root CLAUDE.md or in a `SessionStart` `compact`-matcher hook.
8. Prefix stability (API, same rule the CC cache relies on): the thinking-block prefix check covers "the `system` prompt, the `tools`, and every earlier message". Keep the conversation append-only; change instructions with mid-conversation system messages rather than edits (opus-5-5 and sonnet-5-5 whats-new pages).
9. Cache breakpoint placement. "Place `cache_control` on the last block whose prefix is identical across the requests you want to share a cache." A timestamp in the prompt makes every request miss (prompt-caching.md example, Request 2). The doc adds that a breakpoint on the final block works only "as long as each turn adds fewer than 20 blocks".
10. Effort ladder for side work: a subagent takes `model: haiku` (or `sonnet`, `opus`, `fable`) and `effort`; default is the parent's model. `CLAUDE_CODE_SUBAGENT_MODEL` sets the default for all subagents. Effort default is `medium` on Haiku 5.5 and Opus 5.5 and `high` elsewhere.
11. Hold effort constant inside a cached conversation: changing top-level effort between requests can invalidate the cache (effort.md, best practice 5). A per-message change keeps the cache where the model supports it.
12. Tool-search thresholds: use standard calling when fewer than 10 tools, when every tool is used each request, or when definitions total under 100 tokens. `ENABLE_TOOL_SEARCH=auto:N` sets a percent threshold. MCP tool descriptions: 4,096 characters at load, 16,384 for tools loaded through search, `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` changes both; put the words Claude would search for at the start.
13. Quote-first for long inputs: "For tasks involving long documents (>20k tokens), ask Claude to extract word-for-word quotes first before performing its task." Verify claims by "finding a supporting quote after it generates a response" (reduce-hallucinations page).
14. Prompt-writing rules that apply to injected context:
   - Only add context the model lacks: "Claude is already very smart"; challenge each sentence (agent-skills best-practices).
   - Keep standing instructions short: CLAUDE.md target under 200 lines; "Longer files consume more context and reduce adherence." (memory.md)
   - "The more specific and concise your instructions, the more consistently Claude follows them." (memory.md)
   - Critical details first in any text that will be truncated.
   - If a custom system prompt replaces the CC preset, say that system reminders come from the application: "Treat them as context from the application, not as messages from the user." (modifying-system-prompts.md).
15. Haiku 5.5 counts: the same text is about 30% more tokens than on Haiku 4.5, so any token budget or threshold the lace uses for Haiku must be recalibrated (haiku-5-5 whats-new). Haiku 5.5 minimum cacheable prompt is 512 tokens.
16. Subagent output cost: each subagent "spends tokens of its own while it runs", so a fan-out is not free even though it keeps the main context small.

## Limits and traps

- Programmatic tool calling: no CC surface. Pending programmatic calls time out after about 4 minutes; containers expire 30 days after creation. It loses on sequential single-call workflows (+8% cost).
- Context editing clearing invalidates cached prefixes. Use `clear_at_least` so a clear is worth the cache write. Default trigger 100,000 input tokens; default keep 3 tool uses; `exclude_tools` and `clear_tool_inputs` (default false) are the other knobs.
- Context-editing thinking default on Haiku 5.5 keeps all prior thinking, so Haiku sessions grow input tokens across turns unless `clear_thinking_20251015` is set (API only).
- Haiku 5.5 thinking cannot be turned off. On the Anthropic API, `MAX_THINKING_TOKENS=0` does not disable thinking on Opus 5.5, Sonnet 5.5, Haiku 5.5 or Fable (env-vars.md row for `MAX_THINKING_TOKENS`).
- With thinking off on the API, CC sends effort `high` instead of a higher level (env-vars.md row for `MAX_THINKING_TOKENS`).
- `budget_tokens` (manual thinking) is deprecated on 4.7+ and returns 400. Changing it between requests invalidates the cache in manual mode (extended-thinking.md).
- Compaction-at-threshold runs inside the request that reaches the trigger; it is not in the background and cannot be paused. The doc's own advice: "Use on-demand compaction wherever it is available."
- Batch: most batches finish within 1 hour but results may take up to 24 h; a batch can expire and not finish.
- Structured outputs: the injected schema prompt costs input tokens, and changing `output_config.format` invalidates the cache for that thread.
- Fine-grained streaming: partial or invalid JSON can arrive; a response that stops at max_tokens may be incomplete. It is a latency feature only.
- `updatedToolOutput`: side effects happened; the value must match the tool's output shape or Claude silently gets the original; telemetry does not see the replacement.
- Hook text is capped at 10,000 chars. A `UserPromptSubmit` command/HTTP/MCP hook that hits its timeout is cancelled and its `additionalContext` is discarded (hooks.md, timeout paragraph).
- Tool search is MCP-only in CC. It is off when `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` is set (mcp.md "Configure tool search"). It is not supported on Microsoft Foundry deployments hosted on Azure.
- Gateways: a gateway that drops the beta header or forwards `context_management` to an upstream that rejects it gets `400 ... Extra inputs are not permitted` (errors.md). CC retries without the field once, then omits it.
- Auto memory: a `MEMORY.md` write over 200 lines or 25 KB still succeeds, but is only partly loaded.
- Conflict to resolve: `env-vars.md` says `CLAUDE_CODE_EFFORT_LEVEL` "overrides `--effort`", but a grep of `cli-reference.md` finds no `--effort` flag. Treat `--effort` as unconfirmed until checked against the CLI.
- No measured savings exist in the mirror for: context editing, memory tool, compaction, effort, thinking budget, fine-grained streaming, hook output replacement, cache multipliers as realised savings, and structured outputs. The only percentages are the programmatic-calling and tool-search ones above.

## Gaps for the lace

1. Per-step effort choice. The model cannot change effort within a session except `/effort` or a subagent `effort` field. Idea: the lace chooses effort at subagent creation (frontmatter, one file per lane) and sets `CLAUDE_CODE_EFFORT_LEVEL` only at session start. Per-turn switching needs the API per-message effort, which CC does not expose (not verified).
2. Tool-result trimming per command. `PostToolUse` `updatedToolOutput` lets code cut a Bash, Grep or Read result before the model sees it, but no code does it today. Idea: a per-command filter that keeps the error lines, the first and last N lines, and the counts; it must emit the exact `stdout/stderr/interrupted/isImage` shape. Test shape on one real call first.
3. Argument caps. `PreToolUse` `updatedInput` can cap a whole-file read to a line range or add a head limit. No code does this. Idea: for files in the lace index, rewrite `Read` to the function's line range, with `additionalContext` naming the range.
4. Subagent brief. `SubagentStart` accepts `additionalContext` (hooks.md, "Context only" row). Today the model writes the delegation message ("Claude composes a delegation message that summarizes the task"). Idea: code writes the brief from the lace index (file, lines, goal, done-test) and injects it at `SubagentStart`, so the model writes nothing.
5. Compaction survival without model work. Idea: the lace core goes in root CLAUDE.md (survives compaction) and a `SessionStart` hook with matcher `compact` re-injects the current focus. Neither needs the model to re-summarise.
6. Cache-stable injection. Idea: keep injected text in `additionalContext` at the end of each turn and keep CLAUDE.md and tool lists fixed within a session. Whether CC caches around injected reminders is NOT IN CONTEXT; measure with `cache_read_input_tokens` if the usage field is visible.
7. Thinking-clearing. Only the API clears thinking. There is no CC knob except `MAX_THINKING_TOKENS` (session-wide, fixed). Idea: none without the API; note that Haiku 5.5 cannot switch thinking off.
8. Token recount. Haiku 5.5 uses ~30% more tokens for the same text, and there is no offline counter in these docs (the token-counting endpoint is API). Idea: the lace keeps a per-model multiplier table (1.0 for Haiku 4.5 baseline, ~1.3 for Haiku 5.5) and budgets context in characters divided by a calibrated chars-per-token figure. The chars-per-token figure is NOT IN CONTEXT.
9. Repeat-task routing. Tool search, effort and subagent model are all declared per file, so the lace can pick a lane from the task's file list with no model call. The docs do not describe a routing hook; this stays a gap.
10. Long-context pre-extraction. The quote-first pattern is a model step. Idea: code pre-extracts the lines the task needs (grep with line numbers) and injects them as quoted evidence, so the model verifies rather than searches.

## Evidence

Q| <mirror>/cc/hooks.md | Replaces the tool's output with the provided value before it is sent to Claude
Q| <mirror>/cc/hooks.md | `updatedToolOutput` only changes what Claude sees.
Q| <mirror>/cc/hooks.md | The tool has already run by the time the hook fires
Q| <mirror>/cc/hooks.md | Telemetry such as OpenTelemetry tool spans and analytics events also captures the original output before the hook runs
Q| <mirror>/cc/hooks.md | `updatedInput` directly under `hookSpecificOutput` replaces a tool's arguments before it runs.
Q| <mirror>/cc/hooks.md | The `additionalContext` field passes a string from your hook into Claude's context window.
Q| <mirror>/cc/hooks.md | Write the text as factual statements rather than imperative system instructions.
Q| <mirror>/cc/hooks.md | Text framed as out-of-band system commands can trigger Claude's prompt-injection defenses
Q| <mirror>/cc/hooks.md | If a value exceeds 10,000 characters, Claude Code writes the text to a file in the session directory
Q| <mirror>/cc/hooks.md | A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters
Q| <mirror>/cc/hooks.md | Claude Code saves the injected text in the session transcript.
Q| <mirror>/cc/hooks.md | its output, including any `additionalContext`, is discarded
Q| <mirror>/cc/hooks.md | SessionStart, SubagentStart, PostModelSwitch | Context only
Q| <mirror>/cc/hooks.md | Before a tool call executes. Can block it
Q| <mirror>/cc/context-window.md | Right after compaction, Claude Code re-reads up to five of the files Claude has read or edited in the session
Q| <mirror>/cc/context-window.md | capped at 5,000 tokens per skill and 25,000 tokens total; oldest dropped first
Q| <mirror>/cc/context-window.md | Context that hooks added earlier | Summarized with the rest of the conversation
Q| <mirror>/cc/context-window.md | Claude Code runs them and adds their output to the compacted context
Q| <mirror>/cc/context-window.md | so compaction summarizes them away with everything else
Q| <mirror>/cc/context-window.md | Old conversation crowds out the files you need next and costs tokens on every message.
Q| <mirror>/cc/env-vars.md | `auto` turns tool search on once definitions reach 10% of the context window
Q| <mirror>/cc/env-vars.md | Set to `1` to disable automatic compaction
Q| <mirror>/cc/env-vars.md | Set the effort level for supported models. Values: `low`, `medium`, `high`, `xhigh`, or `max`.
Q| <mirror>/cc/env-vars.md | `CLAUDE_CODE_EFFORT_LEVEL` overrides `--effort` and `/effort`
Q| <mirror>/cc/env-vars.md | except on Opus 5.5, Sonnet 5.5, Haiku 5.5, and the Fable models
Q| <mirror>/cc/env-vars.md | Claude Code caps it at one token below the request
Q| <mirror>/cc/env-vars.md | Maximum number of tokens allowed in MCP tool responses (default: 25000).
Q| <mirror>/cc/env-vars.md | Set to `1` to prevent loading any CLAUDE.md memory files into context
Q| <mirror>/cc/errors.md | Claude Code sends beta-only fields such as `context_management`
Q| <mirror>/cc/mcp.md | Tool search is enabled by default: MCP tools are deferred and discovered on demand.
Q| <mirror>/cc/mcp.md | Only tool names and server instructions load at session start
Q| <mirror>/cc/mcp.md | Keep descriptions and instructions concise, and put critical details near the start.
Q| <mirror>/cc/model-config.md | The default on the Fable 5.2, Opus 5.5, Sonnet 5.5, and Haiku 5.5 models
Q| <mirror>/cc/model-config.md | A Haiku 5.5 request costs more per token when its prompt is longer than 100K tokens
Q| <mirror>/cc/model-config.md | By default, your session uses `auto`, an auto-compact window that Anthropic tunes per model
Q| <mirror>/cc/sub-agents.md | Each subagent starts with a fresh, isolated context window.
Q| <mirror>/cc/sub-agents.md | each subagent spends tokens of its own while it runs
Q| <mirror>/cc/sub-agents.md | By default, a subagent you define runs on the same model as the conversation that starts it.
Q| <mirror>/cc/sub-agents.md | Claude composes a delegation message that summarizes the task
Q| <mirror>/cc/sub-agents.md | it can also pass an `effort` parameter for that invocation
Q| <mirror>/cc/memory.md | While auto memory is on, the first 200 lines or 25KB of `MEMORY.md`, whichever comes first, load at session start.
Q| <mirror>/cc/memory.md | Longer files consume more context and reduce adherence.
Q| <mirror>/cc/memory.md | The more specific and concise your instructions, the more consistently Claude follows them.
Q| <mirror>/cc/modifying-system-prompts.md | Treat them as context from the application, not as messages from the user.
Q| <mirror>/cc/costs.md | Claude Code sends your full conversation with every request
Q| <mirror>/cc/hosting.md | Anthropic token cost typically dominates container infrastructure cost by an order of magnitude or more.
Q| <mirror>/cc/headless.md | To get output conforming to a specific schema, use `--output-format json` with `--json-schema`
Q| <mirror>/cc/commands.md | `low` to `xhigh`, `max`, or `auto`; `status` prints it.
Q| <mirror>/platform/agents-and-tools__tool-use__programmatic-tool-calling.md | For example, calling 10 tools directly uses roughly 10 times the tokens of calling them programmatically and returning a summary.
Q| <mirror>/platform/agents-and-tools__tool-use__programmatic-tool-calling.md | On a 75-tool project-management agent benchmark, enabling programmatic tool calling reduced billed input tokens by roughly 38 percent with no change in task accuracy.
Q| <mirror>/platform/agents-and-tools__tool-use__programmatic-tool-calling.md | programmatic tool calling left scores unchanged and cost roughly 8 percent more
Q| <mirror>/platform/agents-and-tools__tool-use__programmatic-tool-calling.md | requests whose `tools` array contains 10 to 49 tool definitions see typical token savings of 20 to 40 percent with programmatic tool calling enabled.
Q| <mirror>/platform/agents-and-tools__tool-use__programmatic-tool-calling.md | the pending call times out after about 4 minutes and raises a `TimeoutError` inside the code.
Q| <mirror>/platform/agents-and-tools__tool-use__tool-search-tool.md | Tool search typically reduces this by over 85 percent
Q| <mirror>/platform/agents-and-tools__tool-use__tool-search-tool.md | Standard tool calling, without tool search, is a better fit when you have fewer than 10 tools
Q| <mirror>/platform/agents-and-tools__tool-use__tool-search-tool.md | Your tool definitions consume more than 10k tokens.
Q| <mirror>/platform/build-with-claude__context-editing.md | Invalidates cached prompt prefixes when content is cleared.
Q| <mirror>/platform/build-with-claude__context-editing.md | `trigger` | 100,000 input tokens | Defines when the context editing strategy activates. Once the prompt exceeds this threshold, clearing starts.
Q| <mirror>/platform/build-with-claude__context-editing.md | Haiku | Claude Haiku 5.5 and later | Claude Haiku 4.5 and earlier
Q| <mirror>/platform/build-with-claude__compaction-threshold.md | Opt in with a `compact_20260112` edit; compaction starts at 150,000 input tokens by default.
Q| <mirror>/platform/build-with-claude__compaction.md | Use on-demand compaction wherever it is available.
Q| <mirror>/platform/agents-and-tools__tool-use__memory-tool.md | When the memory tool is enabled, Claude automatically checks its memory directory before starting a task.
Q| <mirror>/platform/agents-and-tools__tool-use__memory-tool.md | Do not create new files unless necessary.
Q| <mirror>/platform/build-with-claude__effort.md | Most efficient. Significant token savings with some capability reduction.
Q| <mirror>/platform/build-with-claude__effort.md | Combine multiple operations into fewer tool calls
Q| <mirror>/platform/build-with-claude__effort.md | Changing the top-level effort value between requests can invalidate all or part of the
Q| <mirror>/platform/build-with-claude__extended-thinking.md | Claude 4.7 and later models do not support it and reject requests that use it, returning a 400 error.
Q| <mirror>/platform/build-with-claude__extended-thinking.md | Thinking tokens count toward the `max_tokens` limit for the turn
Q| <mirror>/platform/agents-and-tools__tool-use__fine-grained-tool-streaming.md | without server-side buffering or JSON validation
Q| <mirror>/platform/agents-and-tools__tool-use__fine-grained-tool-streaming.md | you might receive partial or invalid JSON
Q| <mirror>/platform/build-with-claude__batch-processing.md | All usage is charged at 50 percent of the standard API prices.
Q| <mirror>/platform/build-with-claude__batch-processing.md | with most batches completing within 1 hour
Q| <mirror>/platform/build-with-claude__batch-processing.md | Batches expire if processing does not complete within 24 hours.
Q| <mirror>/platform/build-with-claude__structured-outputs.md | Structured outputs guarantee schema-compliant responses through constrained decoding:
Q| <mirror>/platform/build-with-claude__structured-outputs.md | The injected prompt costs you tokens like any other system prompt.
Q| <mirror>/platform/build-with-claude__structured-outputs.md | Changing the `output_config.format` parameter invalidates any
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Cache read tokens are 0.1 times the base input tokens price
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Cache write tokens with a 5-minute TTL are 1.25 times the base input tokens price.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Cache write tokens with a 1-hour TTL are 2 times the base input tokens price.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Place `cache_control` on the last block whose prefix is identical across the requests you want to share a cache.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | The timestamp differs, so the prefix hash at block 6 differs.
Q| <mirror>/platform/models__haiku-5-5__whats-new-haiku-5-5.md | The minimum cacheable prompt length is 512 tokens, down from 4,096 on Claude Haiku 4.5
Q| <mirror>/platform/models__haiku-5-5__whats-new-haiku-5-5.md | the same input text produces approximately 30 percent more tokens on Claude Haiku 5.5 than on Claude Haiku 4.5
Q| <mirror>/platform/models__opus-5-5__whats-new-opus-5-5.md | This prefix check covers the `system` prompt, the `tools`, and every earlier message.
Q| <mirror>/platform/models__opus-5-5__whats-new-opus-5-5.md | Keep the conversation append-only: change instructions or tools with
Q| <mirror>/platform/test-and-evaluate__strengthen-guardrails__reduce-hallucinations.md | For tasks involving long documents (>20k tokens), ask Claude to extract word-for-word quotes first before performing its task.
Q| <mirror>/platform/test-and-evaluate__strengthen-guardrails__reduce-hallucinations.md | You can also have Claude verify each claim by finding a supporting quote after it generates a response.
Q| <mirror>/platform/test-and-evaluate__strengthen-guardrails__reduce-latency.md | offers the fastest response times while maintaining high intelligence
Q| <mirror>/platform/agents-and-tools__agent-skills__best-practices.md | **Default assumption:** Claude is already very smart
Q| <mirror>/platform/build-with-claude__prompt-engineering__overview.md | All prompting techniques (from clarity and examples to XML structuring, role prompting, thinking, and prompt chaining)
Q| <mirror>/platform/build-with-claude__context-windows.md | For more on why long contexts degrade and how to engineer around it
Q| <mirror>/platform/build-with-claude__context-editing.md | `keep` | 3 tool uses | Defines how many recent tool use/result pairs to keep after clearing occurs.
Q| <mirror>/platform/build-with-claude__compaction-threshold.md | Compaction starts when input tokens reach the trigger, 150,000 by default and at least 50,000.
Q| <mirror>/platform/models__haiku-5-5__whats-new-haiku-5-5.md | Expect more input tokens in multi-turn conversations.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | In a growing conversation the final block works as long as each turn adds fewer than 20 blocks
Q| <mirror>/cc/model-config.md | `auto` is 400K, so your session compacts near 400K tokens
Q| <mirror>/cc/context-window.md | Truncation keeps the start of the file, so put the most important instructions near the top
