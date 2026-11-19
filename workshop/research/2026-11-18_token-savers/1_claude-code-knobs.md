# Claude Code: what changes token use (docs at code.claude.com/docs/en/, read 2026-11-18)

## Skills (skills.md)
- At start only name + description load; the body enters on use and stays. Listing text is cut at 1,536 chars per skill.
- `SLASH_COMMAND_TOOL_CHAR_BUDGET`: budget for all skill listings, 1% of the context window, fallback 8,000 chars.
- `disable-model-invocation: true`: the skill is not listed to the model at all (manual only).
- `context: fork` + `agent:`: the skill runs in a subagent; only its result returns.
- `paths:` globs: the skill activates only for matching files. Nested `.claude/skills/` in a subfolder load on first read there.
- After compaction, used skill bodies come back capped at 5,000 tokens each, 25,000 in all.

## Subagents (sub-agents.md)
- A subagent gets a fresh prompt, the task and CLAUDE.md; not the parent's history. Only its final report returns.
- Fields: `model`, `tools`, `disallowedTools`, `skills` (preloaded whole), `memory`, `effort`, `background`, `maxTurns`, `isolation: worktree`.
- Model order: per call > agent file > `CLAUDE_CODE_SUBAGENT_MODEL` > parent. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` beats the agent file (v2.1.257+).
- `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` (20), `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (3).

## MCP (mcp.md)
- Tool search (deferred tool definitions) is on by default. `ENABLE_TOOL_SEARCH=false` loads every definition on every request: never set it.
- `MAX_MCP_OUTPUT_TOKENS` default 25,000. Results over 50,000 chars go to a file.
- Per-project on/off: `enabledMcpjsonServers` / `disabledMcpjsonServers`.

## Memory (memory.md)
- CLAUDE.md above the working folder loads at launch; one in a subfolder loads when a file there is read. Target under 200 lines.
- `@path` imports do not reduce cost.
- `.claude/rules/*.md` with `paths:` load only when a matching file is read or edited. Found recursively.
- Auto memory: first 200 lines or 25 KB of MEMORY.md every session. `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` turns it off.
- `claudeMdExcludes` skips named CLAUDE.md files.

## Hooks (hooks.md)
- 33 events, among them SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PostToolBatch, PreCompact, PostCompact, PreModelSwitch, SubagentStart, Stop, InstructionsLoaded.
- `additionalContext` and hook stdout are capped at 10,000 chars.
- PreToolUse `updatedInput` rewrites a call. With no `permissionDecision`, auto mode can deny the changed call; with `"allow"` the permission prompt is skipped. Checked in the docs after the report.
- PostToolUse `updatedToolOutput` replaces what the model sees of a tool's result (Bash shape: stdout, stderr, interrupted, isImage). Checked in the docs after the report.
- PreModelSwitch gets `context_tokens`, `prompt_cache_warm`, `estimated_cache_write_usd` and may answer allow, deny or ask. Checked in the docs after the report.
- Hook types: command, http, mcp_tool, prompt, agent.

## Compaction and cache (context-window.md, prompt-caching.md)
- `/compact <focus>`, `/context`, `/clear`. `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` compacts earlier.
- Cache is emptied by: `/model`, an effort change, a fast-mode toggle, connecting or removing an MCP server whose tools are not deferred, compaction.
- Cache is kept by: file edits, skill use, output style, permission mode, spawning a subagent.
- TTL: `promptCacheTtl` / `CLAUDE_CODE_PROMPT_CACHE_TTL` (5m or 1h).

## Output side (env-vars.md)
- `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` (25,000), `BASH_MAX_OUTPUT_LENGTH` (30,000 chars), `CLAUDE_CODE_MAX_OUTPUT_TOKENS`.
- `effortLevel` / `CLAUDE_CODE_EFFORT_LEVEL`. `MAX_THINKING_TOKENS` only on fixed-budget models.
- `--bare` / `CLAUDE_CODE_SIMPLE=1`: minimal system prompt, three tools.

## Costs noted (costs.md)
- `/loop` and scheduled tasks re-send the whole context on every firing.
- Agent teams: about 7x tokens in plan mode.

## Not confirmed by the agent
Output styles' token effect, fast mode, plugin `settings.json` keys, MCP `@` mentions, context editing settings.
