I couldn't check any of the claims. The note names only online documentation pages (code.claude.com/docs/en/*.md), and I can only read local files, so I had no way to fetch them. I found no local copies of those pages: `0_report.md` does not exist, and I couldn't list the folder (reading it as a file gives EISDIR). Every claim below is therefore **NOT CHECKED (source unreachable)**, and I have no source sentences to quote.

Two things I did see:
- The folder README says each report tags claims `[V]` (checked against the primary page that day), `[S]`, `[M]`, or UNVERIFIED (README.md:3-5). This note has none of those tags, so it doesn't show how each claim was checked.
- Lines 32–34 say "Checked in the docs after the report", but they don't say who checked or when. I couldn't confirm that either.

## Claims and sources

All sources are code.claude.com/docs/en/ pages, read 2026-11-18 according to the note (1_claude-code-knobs.md:1).

| # | Claim (line) | Source named | Verdict |
|---|---|---|---|
| 1 | At start only a skill's name and description load. The body enters when used and stays (:4) | skills.md | NOT CHECKED |
| 2 | Each skill's listing text is cut at 1,536 chars (:4) | skills.md | NOT CHECKED |
| 3 | `SLASH_COMMAND_TOOL_CHAR_BUDGET` is 1% of the context window, with a fallback of 8,000 chars (:5) | skills.md | NOT CHECKED |
| 4 | `disable-model-invocation: true` stops the skill being listed to the model (:6) | skills.md | NOT CHECKED |
| 5 | `context: fork` + `agent:` runs the skill in a subagent, and only the result returns (:7) | skills.md | NOT CHECKED |
| 6 | `paths:` globs limit a skill to matching files. Nested `.claude/skills/` folders load on the first read there (:8) | skills.md | NOT CHECKED |
| 7 | After compaction, skill bodies come back capped at 5,000 tokens each and 25,000 in total (:9) | skills.md | NOT CHECKED |
| 8 | A subagent gets a fresh prompt, the task and CLAUDE.md, but not the parent's history. Only its final report returns (:12) | sub-agents.md | NOT CHECKED |
| 9 | Subagent fields: model, tools, disallowedTools, skills, memory, effort, background, maxTurns, isolation: worktree (:13) | sub-agents.md | NOT CHECKED |
| 10 | Model order is per call > agent file > `CLAUDE_CODE_SUBAGENT_MODEL` > parent (:14) | sub-agents.md | NOT CHECKED |
| 11 | `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` overrides the agent file, from v2.1.257 (:14) | sub-agents.md | NOT CHECKED |
| 12 | `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` defaults to 20 and `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` to 3 (:15) | sub-agents.md | NOT CHECKED |
| 13 | Tool search is on by default. `ENABLE_TOOL_SEARCH=false` loads every definition on every request (:18) | mcp.md | NOT CHECKED ("never set it" is advice, not a fact) |
| 14 | `MAX_MCP_OUTPUT_TOKENS` defaults to 25,000, and results over 50,000 chars go to a file (:19) | mcp.md | NOT CHECKED |
| 15 | `enabledMcpjsonServers` / `disabledMcpjsonServers` switch servers on or off per project (:20) | mcp.md | NOT CHECKED |
| 16 | CLAUDE.md files above the working folder load at launch, and subfolder ones load on read. The target is under 200 lines (:23) | memory.md | NOT CHECKED |
| 17 | `@path` imports do not reduce cost (:24) | memory.md | NOT CHECKED |
| 18 | `.claude/rules/*.md` files with `paths:` load only when a matching file is read or edited, and rules are found recursively (:25) | memory.md | NOT CHECKED |
| 19 | Auto memory loads the first 200 lines or 25 KB of MEMORY.md, and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` turns it off (:26) | memory.md | NOT CHECKED |
| 20 | `claudeMdExcludes` skips named CLAUDE.md files (:27) | memory.md | NOT CHECKED |
| 21 | There are 33 hook events, including the ones listed (:30) | hooks.md | NOT CHECKED |
| 22 | `additionalContext` and hook stdout are capped at 10,000 chars (:31) | hooks.md | NOT CHECKED |
| 23 | PreToolUse `updatedInput` rewrites a call. Without `permissionDecision`, auto mode can deny the call, and `"allow"` skips the prompt (:32) | hooks.md | NOT CHECKED |
| 24 | PostToolUse `updatedToolOutput` replaces the output the model sees, in the Bash shape (:33) | hooks.md | NOT CHECKED |
| 25 | PreModelSwitch gets `context_tokens`, `prompt_cache_warm` and `estimated_cache_write_usd`, and can answer allow, deny or ask (:34) | hooks.md | NOT CHECKED |
| 26 | Hook types are command, http, mcp_tool, prompt and agent (:35) | hooks.md | NOT CHECKED |
| 27 | `/compact <focus>`, `/context` and `/clear` exist, and `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` makes compaction happen earlier (:38) | context-window.md | NOT CHECKED |
| 28 | The cache is emptied by `/model`, an effort change, a fast-mode toggle, adding or removing an MCP server whose tools are not deferred, and compaction (:39) | prompt-caching.md | NOT CHECKED |
| 29 | The cache is kept through file edits, skill use, output style, permission mode and spawning a subagent (:40) | prompt-caching.md | NOT CHECKED |
| 30 | `promptCacheTtl` / `CLAUDE_CODE_PROMPT_CACHE_TTL` can be 5m or 1h (:41) | prompt-caching.md | NOT CHECKED |
| 31 | Defaults: `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` 25,000 and `BASH_MAX_OUTPUT_LENGTH` 30,000 chars. `CLAUDE_CODE_MAX_OUTPUT_TOKENS` exists (:44) | env-vars.md | NOT CHECKED |
| 32 | `effortLevel` / `CLAUDE_CODE_EFFORT_LEVEL` exist, and `MAX_THINKING_TOKENS` works only on fixed-budget models (:45) | env-vars.md | NOT CHECKED |
| 33 | `--bare` / `CLAUDE_CODE_SIMPLE=1` gives a minimal system prompt and three tools (:46) | env-vars.md | NOT CHECKED |
| 34 | `/loop` and scheduled tasks re-send the whole context every time they fire (:49) | costs.md | NOT CHECKED |
| 35 | Agent teams use about 7x tokens in plan mode (:50) | costs.md | NOT CHECKED |

Line 53 lists topics the note itself marks as unconfirmed: output styles, fast mode, plugin `settings.json` keys, MCP `@` mentions and context editing settings. They make no claim, so there is nothing to check.

To actually check these, run this again with an agent that can fetch web pages, or save the named doc pages into the repo so they can be read locally.
