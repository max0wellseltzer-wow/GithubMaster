# Docs-hooks ground note: Claude Code hooks

Sources (read-only mirror): hooks.md (4459 lines) and hooks-guide.md (1085 lines), both under <mirror>/cc/. The docs state no measured effects, so every "measured effect" cell says "not measured" unless a number is a documented limit (a cap or a default), which is not an effect. No repo fact is cited; all evidence is Q-lines in the Evidence section, keyed by the Ev: name in the table.

## What exists

Columns: name | model work it replaces or avoids | event or command it runs on | mechanism | measured effect | evidence key

| name | model work replaced or avoided | event / command | mechanism (one line) | measured effect | evidence |
| :- | :- | :- | :- | :- | :- |
| SessionStart | re-explaining branch, state, conventions; re-injecting after /compact; resume cost guess | SessionStart, matchers startup/resume/clear/compact/fork | stdout or additionalContext lands before first prompt; also sessionTitle, watchPaths, reloadSkills; initialUserMessage only with -p; resume adds context_tokens, seconds_since_last_response, prompt_cache_likely_expired | not measured | Ev:SessionStart |
| Setup | one-time CI/script preparation | `--init-only`, `-p --init`, `-p --maintenance` | command hooks only; cannot block; no output effect | not measured | Ev:Setup |
| UserPromptSubmit | model judging whether a prompt needs context; prompt gating | every prompt, plus scheduled/loop turns, background-subagent reports, cross-session messages | decision block rejects prompt; additionalContext or plain stdout injected; sessionTitle; cannot rewrite prompt | not measured | Ev:UserPromptSubmit |
| UserPromptExpansion | blocking or annotating a typed /skill or MCP prompt | typed slash command, expansion_type slash_command or mcp_prompt | decision block; additionalContext; matcher is command_name | not measured | Ev:UserPromptExpansion |
| PreSkillShellCommand | model reasoning about injected `!` commands in a skill | command runs while a skill loads | can only block (exit 2, deny, decision block); prompt and agent types cannot run here | not measured | Ev:PreSkillShellCommand |
| PreToolUse | tool calls the model would make wrongly; argument fixes; permission judgment | every tool call incl. MCP and Agent | permissionDecision allow/deny/ask/defer; updatedInput replaces args; additionalContext next to result | not measured | Ev:PreToolUse |
| PermissionRequest | the human click for known-safe calls | permission prompt, about to show | decision.behavior allow/deny; updatedInput; updatedPermissions (setMode, rules); exit 2 is not a decision | not measured | Ev:PermissionRequest |
| PermissionDenied | model guessing whether to retry after auto-mode denial | auto-mode classifier denial only | output retry true tells model it may retry; cannot reverse the denial | not measured | Ev:PermissionDenied |
| PostToolUse | tool output the model would read in full; per-result hints | tool success, matcher on tool name | updatedToolOutput replaces what model sees (shape must match); additionalContext; decision block adds reason | not measured | Ev:PostToolUse |
| PostToolUseFailure | error-explanation turns | tool failure (not validation or permission rejects) | additionalContext only | not measured | Ev:PostToolUseFailure |
| PostToolBatch | one hint per parallel batch instead of one per tool | after all parallel calls resolve, before next model call | additionalContext once; decision block or continue false stops loop; tool_calls[] with serialized tool_result | not measured | Ev:PostToolBatch |
| SubagentStart | briefing a subagent in its first turn | Agent spawn, resume, teammate message; matcher on agent_type | additionalContext only | not measured | Ev:SubagentStart |
| DirectoryAdded | preparing a newly added repo | /add-dir or register_repo_root | side effects only; no decision | not measured | Ev:DirectoryAdded |
| systemMessage | user-visible warning without model | most events (not PreCompact, Setup, ConfigChange, CwdChanged, FileChanged) | shown to user; some events discard it | not measured | Ev:Output |
| Notification | model work on attention pings | idle_prompt (about 60 s), permission_prompt (about 6 s), elicitation and others | side effects only; exit code ignored | not measured | Ev:Notification |
| MessageDisplay | display-only text transforms (strip markdown) | each streamed assistant text batch | displayContent replaces on-screen text only; transcript and model keep original; 10 s default timeout | not measured | Ev:MessageDisplay |
| SubagentStop | subagent completion checks | subagent finish | decision block or continue false; additionalContext; last_assistant_message; agent_transcript_path | not measured | Ev:SubagentStop |
| TaskCreated | naming or format checks on tasks | TaskCreate tool | block (exit 2 or decision) deletes task and returns message as tool error | not measured | Ev:TaskCreated |
| TaskCompleted | "tests pass" gate on task completion without a model call | TaskCompleted | exit 2 or decision block keeps task open; continue false idles teammate | not measured | Ev:TaskCompleted |
| Stop | completion checks; keep working on a deterministic failure | end of each response | decision block with reason continues turn; additionalContext continues; continue false ends; 8-continuation cap | not measured | Ev:Stop |
| StopFailure | alerting on API-error turn ends | turn ends with API error, matcher on error type | output ignored except terminalSequence | not measured | Ev:StopFailure |
| TeammateIdle | keeping a teammate working until an artifact exists | teammate about to go idle | exit 2 or decision block keeps teammate working | not measured | Ev:TeammateIdle |
| InstructionsLoaded | audit of which CLAUDE.md or rules were loaded | CLAUDE.md and .claude/rules loads, session start and lazy | no decision; matcher on load_reason | not measured | Ev:InstructionsLoaded |
| ConfigChange | blocking mid-session settings edits | settings file change | decision block prevents apply (not policy_settings); user and model see nothing | not measured | Ev:ConfigChange |
| CwdChanged | direnv-style env reload on cd | cd in main conversation | CLAUDE_ENV_FILE persistence; watchPaths; cannot block | not measured | Ev:CwdChanged |
| FileChanged | reacting to any writer (Bash, external process) | watched file changed on disk | watchPaths; matcher is the watch list; cannot block | not measured | Ev:FileChanged |
| WorktreeRemove | cleanup of hook-made worktrees | removal of such worktree | non-zero exit fails removal if directory remains | not measured | Ev:WorktreeCreate |
| WorktreeCreate | replacing default worktree creation | --worktree, isolation worktree, EnterWorktree, background session | command prints path as last stdout line; failure fails creation | not measured | Ev:WorktreeCreate |
| PostCompact | logging the new compacted state | after compaction | side effects only; no decision | not measured | Ev:PreCompact |
| PreCompact | steering the compaction summary | /compact or auto compaction | exit 2 or decision block blocks (auto can fail the request); stdout becomes summary instructions, cap 10,000 | not measured | Ev:PreCompact |
| PreModelSwitch | cost judgment before a model switch | /model, picker, /config, fast mode, SDK set_model | allow, deny, or ask; inputs context_tokens, estimated_cache_write_usd; cannot choose or change the model | not measured | Ev:PreModelSwitch |
| PostModelSwitch | model-specific guidance without editing CLAUDE.md | any model change incl. auto fallback and resume | additionalContext with next request; cannot block | not measured | Ev:PostModelSwitch |
| ElicitationResult | observing or blocking an MCP answer | after user answers an elicitation | block declines the response | not measured | Ev:Elicitation |
| Elicitation | auto-answering MCP form requests | MCP server asks for user input | action accept, decline or cancel with content; exit 2 declines | not measured | Ev:Elicitation |
| SessionEnd | cleanup and session logs | session termination, matcher on reason | side effects; hooks share a 1.5 s budget | not measured | Ev:SessionEnd |
| handler: mcp_tool | calling a tool on a configured MCP server | all events | input supports ${path} substitution from hook JSON; isError non-blocking unless onFailure block | not measured | Ev:Handlers |
| handler: command | any deterministic code | all events that accept command | stdin JSON; exit 0/2 or stdout JSON; exec form with args | not measured | Ev:Handlers |
| handler: http | code on a remote service | all events | POST JSON body; same JSON output; env vars only via allowedEnvVars | not measured | Ev:Handlers |
| handler: prompt | NOT a saving: one model call per hook fire | 12 events incl. PreToolUse, Stop | single-turn LLM returns ok, reason, impossible; default model is the background model | not measured | Ev:Handlers |
| handler: agent | NOT a saving: subagent with tools per fire | same as prompt | up to 50 turns; experimental; default timeout 60 s | not measured | Ev:Handlers |
| async: true / asyncRewake | blocking time on slow checks (tests) | command hooks only | runs in background; output returned next turn as additionalContext; asyncRewake exit 2 wakes idle session | not measured | Ev:Async |
| onFailure block | making a broken policy hook fail closed | command, http, mcp_tool | failure, timeout or invalid output blocks like exit 2 | not measured | Ev:Failure |
| if field | process spawns for irrelevant calls | PreToolUse, PostToolUse, PostToolUseFailure, PermissionRequest, PermissionDenied, PreSkillShellCommand | permission-rule syntax such as Bash(git *); skips spawn when no match | not measured | Ev:If |
| matcher | which tool or event instance fires a hook | every event that supports matchers | letters-only string is exact or list; other characters are a regex | not measured | Ev:Matcher |
| Agent telemetry in tool_response | measuring subagent token cost without model work | PostToolUse on Agent (foreground) | totalTokens, usage, totalDurationMs, totalToolUseCount, resolvedModel | not measured | Ev:AgentTelemetry |
| CLAUDE_ENV_FILE | re-running env setup per command | SessionStart, Setup, CwdChanged | export lines appended to file persist into later Bash commands | not measured | Ev:Env |
| terminalSequence | desktop notification or bell without model | all events except noted | OSC 0/1/2/9/99/777 or BEL only | not measured | Ev:Output |

Not in the docs (NOT IN CONTEXT): any hook output that sets the model or effort. effort appears only as an input field. No hook output can rewrite the user prompt text.

## Evidence

Each Q-line is a doc fact: Q| absolute mirror path | verbatim quote. Keys are the Ev: names used above.

Ev:SessionStart
Q| <mirror>/cc/hooks.md | If a plugin finishes loading after the session starts, your prompt can reach Claude without the context from that plugin's hooks
Q| <mirror>/cc/hooks.md | the transcript contains at least one response from Claude, SessionStart hooks also receive the four fields below
Q| <mirror>/cc/hooks.md | hooks can receive a `model` field, and Claude Code doesn't always include it
Q| <mirror>/cc/hooks.md | A hook that only adds context can print it without building JSON
Q| <mirror>/cc/hooks.md | String used as the first user message of the session
Q| <mirror>/cc/hooks-guide.md | Claude Code adds plain text your command writes to stdout to Claude's context
Ev:Setup
Q| <mirror>/cc/hooks.md | Setup hooks can't block; execution continues on any exit code
Ev:UserPromptSubmit
Q| <mirror>/cc/hooks.md | UserPromptSubmit`: can't replace the prompt; it only injects `additionalContext` alongside it
Q| <mirror>/cc/hooks.md | Because this hook runs before every prompt and blocks model processing until it completes, a stuck hook stalls the session
Q| <mirror>/cc/hooks.md | Plain stdout and the `additionalContext` value are each injected as a system reminder that starts with the hook's name
Q| <mirror>/cc/hooks.md | the hook receives that line as you typed it rather than the expanded skill content
Q| <mirror>/cc/hooks.md | A blocking hook isn't a way to keep a secret off disk
Ev:UserPromptExpansion
Q| <mirror>/cc/hooks.md | This event covers the path `PreToolUse` doesn't: a `PreToolUse` hook matching the `Skill` tool fires only when Claude calls the tool
Ev:PreSkillShellCommand
Q| <mirror>/cc/hooks.md | To log or block them with a script you already run on PreToolUse, add the script to this event too
Q| <mirror>/cc/hooks.md | If you configure a `prompt` or `agent` hook on this event, Claude Code can't run it and blocks each command the hook matches
Q| <mirror>/cc/hooks.md | The command runs unless another hook blocks it
Ev:PreToolUse
Q| <mirror>/cc/hooks.md | `"allow"` skips the permission prompt, except for
Q| <mirror>/cc/hooks.md | When multiple PreToolUse hooks return different decisions, precedence is `deny` > `defer` > `ask` > `allow`
Q| <mirror>/cc/hooks.md | Modifies the tool's input parameters before execution. Replaces the entire input object, so include unchanged fields alongside modified ones
Q| <mirror>/cc/hooks.md | A hook that blocks by exiting 2 routes the same way as
Q| <mirror>/cc/hooks.md | Claude sees the stderr message as the denial reason
Q| <mirror>/cc/hooks.md | Claude Code evaluates permission rules and a Bash command's
Q| <mirror>/cc/hooks.md | When your hook returns `updatedInput` with no `permissionDecision` in
Q| <mirror>/cc/hooks.md | PreToolUse previously used top-level `decision` and `reason` fields, but these are deprecated for this event
Q| <mirror>/cc/hooks.md | Runs after Claude creates tool parameters and before processing the tool call
Q| <mirror>/cc/hooks.md | are added without any tool call. Claude Code inserts their contents while building the prompt, so no PreToolUse hook fires for them
Ev:PermissionRequest
Q| <mirror>/cc/hooks.md | Claude Code doesn't read exit code 2 as a decision on this event
Q| <mirror>/cc/hooks.md | with the `permission_prompt` type only after the prompt has waited about six seconds
Q| <mirror>/cc/hooks-guide.md | Matching on `.*` or leaving the matcher empty would auto-approve every tool permission prompt
Ev:PermissionDenied
Q| <mirror>/cc/hooks.md | The hook doesn't run when you deny a permission dialog, when a `PreToolUse` hook blocks a call, or when a `deny` rule matches
Q| <mirror>/cc/hooks.md | When `retry` is `true`, Claude Code adds a message to the conversation telling the model it may retry the tool call
Ev:PostToolUse
Q| <mirror>/cc/hooks.md | updatedToolOutput` only changes what Claude sees. The tool has already run by the time the hook fires
Q| <mirror>/cc/hooks.md | Telemetry such as OpenTelemetry tool spans and analytics events also captures the original output before the hook runs
Q| <mirror>/cc/hooks.md | If your replacement value doesn't match a built-in tool's output shape, Claude can get what the tool returned instead of your replacement
Q| <mirror>/cc/hooks.md | the `Bash` tool returns an object with `stdout`, `stderr`, `interrupted`, and `isImage` fields
Q| <mirror>/cc/hooks.md | For an MCP tool, return a string or an array of content blocks
Q| <mirror>/cc/hooks.md | Claude still sees the original output; to replace it, use `updatedToolOutput`
Q| <mirror>/cc/hooks.md | PostToolUse` fires once per tool, which means it fires concurrently when Claude makes parallel tool calls
Q| <mirror>/cc/hooks.md | Claude Code replays the saved text rather than re-running the hook for past turns
Q| <mirror>/cc/hooks.md | Write the text as factual statements rather than imperative system instructions
Ev:PostToolUseFailure
Q| <mirror>/cc/hooks.md | This event doesn't fire for tool calls rejected before execution
Ev:PostToolBatch
Q| <mirror>/cc/hooks.md | Runs once after every tool call in a batch has resolved, before Claude Code sends the next request to the model
Q| <mirror>/cc/hooks.md | stops the agentic loop before the next model call
Q| <mirror>/cc/hooks.md | tool_response` contains the same content the model receives in the corresponding `tool_result` block
Ev:Notification
Q| <mirror>/cc/hooks.md | Claude needs you to approve a tool use or a sandboxed command's
Ev:MessageDisplay
Q| <mirror>/cc/hooks.md | MessageDisplay is display-only: the replacement text changes only what is rendered on screen
Q| <mirror>/cc/hooks.md | Claude Code holds each batch until your hook returns, so keep the hook fast
Ev:SubagentStart
Q| <mirror>/cc/hooks.md | Runs when Claude spawns a subagent with the Agent tool
Ev:SubagentStop
Q| <mirror>/cc/hooks.md | The `last_assistant_message` field contains the text content of Claude's final response
Ev:TaskCreated
Q| <mirror>/cc/hooks.md | Claude Code deletes the task and returns your message to Claude as the tool's error
Ev:TaskCompleted
Q| <mirror>/cc/hooks.md | With `continue: false`, the teammate goes idle
Ev:Stop
Q| <mirror>/cc/hooks.md | The transcript file is written asynchronously and may lag the in-memory conversation
Q| <mirror>/cc/hooks.md | Claude Code applies an 8-consecutive-continuation cap
Q| <mirror>/cc/hooks.md | The count of consecutive continuations resets each time Claude calls a tool
Q| <mirror>/cc/hooks.md | The `stop_hook_active` field is `true` when Claude Code is already continuing as a result of a stop hook
Q| <mirror>/cc/hooks.md | To give Claude one more instruction before it stops, such as running the tests, return the instruction in the `additionalContext` field
Ev:StopFailure
Q| <mirror>/cc/hooks.md | Claude Code ignores the hook's output and exit code, apart from
Ev:TeammateIdle
Q| <mirror>/cc/hooks.md | the teammate receives the stderr message as feedback and continues working
Ev:InstructionsLoaded
Q| <mirror>/cc/hooks.md | InstructionsLoaded hooks have no decision control
Ev:ConfigChange
Q| <mirror>/cc/hooks.md | policy_settings` changes can't be blocked
Q| <mirror>/cc/hooks.md | A blocked change surfaces no message to you or to Claude
Ev:CwdChanged
Q| <mirror>/cc/hooks.md | CwdChanged hooks have no decision control. They can't block the directory change
Ev:DirectoryAdded
Q| <mirror>/cc/hooks.md | Runs after you add a working directory mid-session with the `/add-dir` command
Ev:FileChanged
Q| <mirror>/cc/hooks.md | FileChanged hooks have no decision control. They can't block the file change from occurring
Ev:WorktreeCreate
Q| <mirror>/cc/hooks.md | WorktreeCreate hooks don't use the standard allow/block decision model
Ev:PreCompact
Q| <mirror>/cc/hooks.md | Claude Code uses its stdout as instructions for the compaction summary
Q| <mirror>/cc/hooks.md | If compaction was triggered proactively before the context limit, Claude Code skips it and the conversation continues uncompacted
Ev:PreModelSwitch
Q| <mirror>/cc/hooks.md | On every other surface, including non-interactive mode with the `-p` flag
Q| <mirror>/cc/hooks.md | Present for `PreToolUse`, `PostToolUse`, `Stop`, `SubagentStop`, and other events with a tool-use context
Q| <mirror>/cc/hooks.md | The last five describe what re-sending the conversation to the new model costs
Q| <mirror>/cc/hooks.md | Claude Code doesn't run PreModelSwitch hooks for switches it makes on its own
Q| <mirror>/cc/hooks.md | A hook that blocks should therefore check `to_model` from its input rather than rely on the matcher alone
Q| <mirror>/cc/hooks.md | It doesn't accept `"defer"`, `updatedInput`, or `additionalContext`
Q| <mirror>/cc/hooks.md | There is no `$CLAUDE_MODEL` environment variable
Ev:PostModelSwitch
Q| <mirror>/cc/hooks.md | and delivers it to Claude with the next request after the switch
Q| <mirror>/cc/hooks.md | It can't block, because the model has already changed
Ev:Elicitation
Q| <mirror>/cc/hooks.md | Declines the request, and no dialog appears
Ev:SessionEnd
Q| <mirror>/cc/hooks.md | hooks share a 1.5-second budget; if your settings set a longer per-hook
Ev:Handlers
Q| <mirror>/cc/hooks.md | send a prompt to a Claude model for single-turn evaluation
Q| <mirror>/cc/hooks.md | spawn a subagent that can use tools like Read, Grep, and Glob to verify conditions before returning a decision
Q| <mirror>/cc/hooks.md | Send the hook input and your prompt to a Claude model, by default the one Claude Code uses for
Q| <mirror>/cc/hooks.md | Optional. The model returns it with `ok: false` when it judges the condition can never be satisfied
Q| <mirror>/cc/hooks.md | After up to 50 turns, the subagent returns a structured
Q| <mirror>/cc/hooks.md | Events that support all five hook types (`command`, `http`, `mcp_tool`, `prompt`, and `agent`):
Q| <mirror>/cc/hooks.md | If more than 12 of them are prompt or agent hooks, 12 of those run at once
Q| <mirror>/cc/hooks.md | Defaults: 600 for `command`, `http`, and `mcp_tool`; 30 for `prompt`; 60 for `agent`
Q| <mirror>/cc/hooks.md | If the tool returns `isError: true`, the hook produces a non-blocking error and execution continues
Q| <mirror>/cc/hooks.md | This field is only available on `type: "command"` hooks
Ev:Async
Q| <mirror>/cc/hooks.md | Async hooks can't block or control Claude's behavior
Q| <mirror>/cc/hooks.md | Hook output is delivered on the next conversation turn. If the session is idle, the response waits until the next user interaction
Q| <mirror>/cc/hooks.md | Exception: an `asyncRewake` hook that exits with code 2 wakes Claude immediately even when the session is idle
Q| <mirror>/cc/hooks.md | Once an async hook is running in the background, Claude Code doesn't enforce `timeout` on it
Q| <mirror>/cc/hooks.md | Claude Code kills any async hook still running at teardown
Ev:Failure
Q| <mirror>/cc/hooks.md | If your script prints an allow, then starts a background process without redirecting that process's stdout and stderr
Q| <mirror>/cc/hooks.md | On most events, when a hook fails or times out, Claude Code still carries out the action
Q| <mirror>/cc/hooks.md | Exit code 1 without valid JSON output is a non-blocking error unless the hook is one
Q| <mirror>/cc/hooks.md | On `PreToolUse`, a timed-out `command`, `http`, or `mcp_tool` hook doesn't block the tool call
Ev:If
Q| <mirror>/cc/hooks.md | Only evaluated on `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest`, `PermissionDenied`, and `PreSkillShellCommand`
Q| <mirror>/cc/hooks.md | rather than a hook to enforce a hard allow or deny
Q| <mirror>/cc/hooks.md | If `true`, Claude Code removes the hook after its first successful run
Ev:Matcher
Q| <mirror>/cc/hooks.md | JavaScript regular expression, unanchored
Q| <mirror>/cc/hooks.md | FileChanged` and `StopFailure` use a narrower exact-match set of letters, digits, `_`, and `|` only
Ev:AgentTelemetry
Q| <mirror>/cc/hooks.md | For background subagents, the tool returns when the task moves to the background, so `tool_response` carries no usage fields
Q| <mirror>/cc/hooks.md | receives the subagent's result and run telemetry in `tool_response`
Q| <mirror>/cc/hooks.md | Token count from the subagent's final API request: input, output, and cache tokens combined
Ev:Env
Q| <mirror>/cc/hooks.md | SessionStart hooks have access to the `CLAUDE_ENV_FILE` environment variable
Q| <mirror>/cc/hooks.md | and both export them as the environment variables
Q| <mirror>/cc/hooks.md | A hook process inherits the parent environment
Ev:Output
Q| <mirror>/cc/hooks.md | Even a `permissionDecision` of `"allow"` doesn't let the action through
Q| <mirror>/cc/hooks.md | A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters
Q| <mirror>/cc/hooks.md | The 10,000-character cap has no setting or environment variable to raise it
Q| <mirror>/cc/hooks.md | Claude Code doesn't ask Claude to read the file, so keep anything Claude must always see within the cap
Q| <mirror>/cc/hooks.md | Claude never sees stderr from a hook that exits 0
Q| <mirror>/cc/hooks.md | Print nothing but the JSON object to stdout
Q| <mirror>/cc/hooks.md | Text framed as out-of-band system commands can trigger Claude's prompt-injection defenses
Q| <mirror>/cc/hooks.md | Claude Code holds back hooks from every settings file, including your own
Q| <mirror>/cc/hooks.md | Claude Code never shows the dialog and treats the folder as trusted
Q| <mirror>/cc/hooks.md | don't read your local `~/.claude/settings.json`
Q| <mirror>/cc/hooks.md | The `if` field holds exactly one permission rule

## Mechanisms worth copying

1. Deny with a reason is a model-visible answer with no tool run. PreToolUse output `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"..."}}` routes the reason to Claude (Ev:PreToolUse quote: exit 2 routes the same way as deny, so Claude sees the reason). JSON deny-reason routing is in the PreToolUse table, not quoted here. Untested as a substitute for a Read: the reason text is the only content delivered.
2. Output shrink with a shape contract. PostToolUse `updatedToolOutput` replaces the result before the model reads it. Bash shape is `{"stdout","stderr","interrupted","isImage"}`; MCP shape is a string or `[{"type":"text","text":...}]` (Ev:PostToolUse). A mismatched shape makes Claude get what the tool returned instead. Side effects and telemetry are not changed (Ev:PostToolUse).
3. Per-result hint: PostToolUse or PreToolUse `additionalContext` lands next to the tool result, so the hint is tied to the exact file or command that triggered it (Ev:PreToolUse, Ev:PostToolUse; hooks.md "Add context for Claude" section).
4. Batch hint once: PostToolBatch `additionalContext` fires once for a parallel batch, where PostToolUse fires per tool (Ev:PostToolBatch).
5. Deterministic completion gate with no model call: a command Stop hook prints `{"decision":"block","reason":"..."}`; check `stop_hook_active` to avoid loops and read `last_assistant_message`, not the transcript (Ev:Stop). A hook can also echo a continuation instruction through additionalContext (Ev:Stop).
6. Narrow auto-approval: PermissionRequest with matcher on one tool and `decision.behavior` allow plus `updatedInput` (guide example for ExitPlanMode, Ev:PermissionRequest). Matchers must stay narrow.
7. Resume cost report: SessionStart on resume receives context_tokens, seconds_since_last_response and prompt_cache_likely_expired before the first request (Ev:SessionStart).
8. Model-switch cost gate: PreModelSwitch receives context_tokens and estimated_cache_write_usd and can return permissionDecision ask or deny (Ev:PreModelSwitch). Only /model in an interactive session can show ask; elsewhere ask is a refusal.
9. Subagent accounting without model work: PostToolUse on Agent receives totalTokens, usage (input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens), totalDurationMs, totalToolUseCount and resolvedModel (Ev:AgentTelemetry). Foreground only; background launch carries no usage fields (hooks.md Agent section).
10. Async verifier: `"async": true` on a command hook (e.g. test run after Write) returns additionalContext on the next turn; the model does not wait (Ev:Async).
11. Fail-closed policy hook: `"onFailure": "block"` on a command hook makes a missing script or timeout block like exit 2 (hooks.md "Block the action when a hook fails"; Ev:Failure).
12. Wording rule: additionalContext should be written as factual statements, not imperative system instructions, or it can trigger prompt-injection defenses (Ev:Output).
13. Exit 2 vs JSON: exit 2 is the simplest block (stderr is the reason). JSON is needed for allow-with-rewrite, ask, defer and additionalContext. Exit 2 still blocks when the JSON says allow (Ev:Output).

## Limits and traps

- No measured effect exists in either doc. Every saving claim must be measured locally. The only numbers are limits and defaults.
- Caps: 10,000 characters per additionalContext, systemMessage, initialUserMessage and plain stdout; overflow is written to a file with a 2,000-character preview, and Claude is not asked to read it (Ev:Output). PreCompact stdout is capped at 10,000 too (hooks.md PreCompact output).
- Stop loop cap: 8 consecutive continuations, reset by any tool call. Override via CLAUDE_CODE_STOP_HOOK_BLOCK_CAP (Ev:Stop).
- Timeouts: command, http, mcp_tool default 600 s; prompt 30 s; agent 60 s; UserPromptSubmit lowered to 30 s; MessageDisplay 10 s; PreModelSwitch and PostModelSwitch 30 s (hooks.md common fields). A timed-out PreToolUse hook does not block unless onFailure block is set (Ev:Failure).
- UserPromptSubmit runs before every prompt and stalls the session while it runs (Ev:UserPromptSubmit).
- Exit 1 is non-blocking; only exit 2 blocks, and only on events that can block. Stop-family events cannot be made fail-closed by onFailure (hooks.md onFailure note).
- Stdout must be only the JSON object. Shell profile echo breaks parsing (hooks.md "Print nothing but the JSON object"). Mixed JSON and text is plain text.
- Background process trap: a hook that prints allow and then starts a process without redirecting stdout and stderr gets its tool call blocked (Ev:Failure; hooks.md background section).
- updatedInput after auto-mode review: the changed call can be denied with text "a hook changed this call's input after auto mode reviewed it" (hooks.md "PreToolUse updatedInput in auto mode"). The docs say a retry with identical input is re-reviewed.
- PreToolUse permissionDecision allow does not skip approval for every case, and updatedInput is evaluated against rules afterwards (Ev:PreToolUse).
- Events that do not fire: PreToolUse for @-referenced files (unless CLAUDE_CODE_DISABLE_FILE_MENTIONS is set, v2.1.299+); PreToolUse and PostToolUse for injected skill commands (use PreSkillShellCommand); PostToolUseFailure for validation and permission rejects (Ev:PreToolUse, Ev:PostToolUseFailure).
- `if` is best-effort and only on six events; it is not a permission boundary (Ev:If).
- MCP tool hooks are unavailable at SessionStart at launch and in Setup (Ev:Handlers, hooks-guide "Events that fire before MCP servers are available"). prompt and agent types cannot run on PreSkillShellCommand, and PermissionDenied output from prompt or agent is discarded.
- Prompt and agent hooks cost model tokens. They are model work, not replacement for it. prompt default model is the background model; agent runs up to 50 turns; up to 12 run at once (Ev:Handlers).
- Async hooks cannot block; output arrives next turn; with -p they are killed at teardown (Ev:Async). Async SessionStart output is deduplicated against the last delivered text.
- Resumed sessions replay saved additionalContext instead of re-running the hook, so timestamps and SHAs go stale (Ev:PostToolUse).
- Workspace trust: interactive sessions hold back hooks from all settings until the folder is trusted; -p and SDK sessions treat the folder as trusted, so a repo's .claude/settings.json hooks run (Ev:Output; hooks.md "Workspace trust").
- Transcript file is written asynchronously and may lag the current turn. Use last_assistant_message on Stop and SubagentStop (Ev:Stop; hooks.md common input fields). The docs give no schema for transcript lines: NOT IN CONTEXT.
- UserPromptSubmit receives a typed /skill line, not the expanded skill; UserPromptExpansion is the hook to match expanded commands (Ev:UserPromptSubmit, Ev:UserPromptExpansion).
- Hooks cannot set or read the model or effort as an output. effort is an input field only (hooks.md common input fields, "effort" row). PreModelSwitch can allow, deny or ask but cannot choose the target. The model name in SessionStart is present only sometimes.

## Gaps for the lace

Each gap is model work no documented hook output does yet. These are ideas, not verified.

1. Focus injection before reads: PreToolUse on Read with additionalContext from a precomputed file-to-steps table (the "what to look at" note). The mechanism exists (PreToolUse additionalContext). Gap is the table, not the hook.
2. Output reduction for large Bash or Read results: PostToolUse updatedToolOutput with deterministic head, tail, dedupe or grep-filter. Mechanism exists; the shape contract must be matched; measured effect is not known.
3. Subagent model routing by code: PreToolUse matcher Agent with updatedInput setting the `model` field (Agent input has a model alias field, hooks.md Agent table). Inference only: updatedInput replaces the whole input and the docs do not state Agent honours a rewritten model. Needs a test.
4. Pre-answer with deny reason: PreToolUse deny whose reason carries a cached answer. Documented that the reason is shown to Claude. Risk: the model may re-issue the tool. Needs a test.
5. Prompt rewriting: not possible (UserPromptSubmit cannot replace the prompt). Only additionalContext can prepend guidance. Gap: a code-side prompt template cannot replace the typed text.
6. Effort or model selection by hook: no hook output sets it. A learned table cannot pick effort per task through hooks; only the Agent model field and settings are candidates.
7. Main-thread per-turn token ledger: docs give token counts only for resume (SessionStart), model switch (PreModelSwitch) and subagent runs (Agent PostToolUse). No documented per-turn main-thread usage field in hook input. Gap: a cost log per turn needs transcript parsing (format not documented here: NOT IN CONTEXT).
8. Deterministic completion gate: command Stop hook already possible; no doc example of a test-runner gate combined with a stop_hook_active loop guard beyond the prompt/agent examples. The code exists; the lace needs its own check script.
10. Idempotent per-session context: SessionStart compact matcher re-injects context after /compact (Ev:SessionStart, guide example). Gap: choosing which facts to re-inject; the hook receives no compaction summary as input (PreCompact input only has trigger and custom_instructions).

