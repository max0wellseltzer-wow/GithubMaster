# Census: what changes usage, and whether a repo can carry it (docs fetched 2026-11-23)

Source: code.claude.com/docs/en/ (settings, settings-reference, env-vars, model-config, costs, mcp, managed-mcp,
skills, memory, sub-agents, hooks, prompt-caching, context-window, output-styles), read by an agent; its words
are a lead until a row is measured. "repo" = a project's .claude/settings.json (env applies after folder trust).

| lever | where | effect | repo | in long-cheap |
|---|---|---|---|---|
| deny a tool by bare name | permissions.deny | its schema leaves requests (docs: only for tools not deferred by tool search; measured here: 32,136 to 15,153 tokens for built-in tools) | yes | deny.tools |
| tool search | ENABLE_TOOL_SEARCH | MCP schemas load on demand; `auto:N` loads up front under N% | yes (env) | deny.tools |
| alwaysLoad | .mcp.json per server | forces a server's tools up front | yes | not set |
| skill listing | skillListingBudgetFraction, skillListingMaxDescChars, skillOverrides, `disable-model-invocation` | listing size; name-only; hidden | yes (MaxDescChars: not stated) | 3% in deny.tools |
| CLAUDE.md | claudeMdExcludes; CLAUDE_CODE_DISABLE_CLAUDE_MDS | skip some or all | yes | not set |
| auto memory | autoMemoryEnabled | MEMORY.md, up to 200 lines or 25 KB | yes | not set |
| bare mode | CLAUDE_CODE_SIMPLE=1 (= --bare) | minimal prompt, Bash/Read/Edit only | env | arm to test |
| git instructions | CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1 | drops commit/PR text and the git status snapshot | yes (env) | yes |
| output caps | BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS | what a result may put in context | yes (env) | yes |
| hook rewrite | PreToolUse updatedInput | e.g. pipe test runs to a tail before they enter context | yes | rtk, trim.pointer |
| forked skills | `context: fork` | the skill runs in a subagent, only its result returns | per skill | arm to test |
| cache TTL | promptCacheTtl / CLAUDE_CODE_PROMPT_CACHE_TTL; subagentPromptCacheTtl | 5m or 1h; main is 1h on a subscription within plan usage by default | yes | 1h, stated |
| cache breakers | model, effort (older models), fast mode, MCP connect with tools up front, compaction | rebuild the cache | behaviour | cache.keep warns |
| effort | effortLevel, CLAUDE_CODE_EFFORT_LEVEL, modelSettings | reasoning tokens; medium is the default on the 5.5 models | yes | default |
| output cap | CLAUDE_CODE_MAX_OUTPUT_TOKENS | max spend per reply | env | not set |
| subagent model | CLAUDE_CODE_SUBAGENT_MODEL (+ _FORCE), CLAUDE_CODE_SUBAGENT_EFFORT | cheaper delegated work | env | arm to test (quality) |
| agent files | model, effort, tools, maxTurns, omitClaudeMd, mcpServers inline, autoCompactWindow | lean subagents; MCP schemas kept out of the main session | yes | arm to test |
| compaction | autoCompactWindow (min 100000), CLAUDE_CODE_AUTO_COMPACT_WINDOW, CLAUDE_AUTOCOMPACT_PCT_OVERRIDE, autoCompactEnabled, DISABLE_AUTO_COMPACT, idleCompaction | when the context is rebuilt | yes | bench sets 100k |
| compact instructions | "# Compact instructions" in CLAUDE.md; PreCompact hook | what the summary keeps | yes | compact.base |
| goal check-ins | CLAUDE_CODE_GOAL_CHECKIN_MINUTES=0 | no idle check-in turns | env | yes |
| loops | /loop, scheduled tasks, cross-session messages (crossSessionInbound) | each fire resends the context | yes (stricter honoured) | not set |
| agent teams | CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS | about 7x tokens in plan mode (docs) | env | never |

Not stated in the docs: the token cost of one deferred MCP tool; any token effect of statusLine, outputStyle or
attribution; the key for prompt suggestions. presetGHM.py now carries a preset's `settings` as well as its `env`.
