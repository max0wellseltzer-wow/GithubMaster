# docs-surfaces-2: the surfaces around a session

Reader: docs-surfaces-2. Source: docs mirror at <mirror>/cc/ (read-only).
Repo facts: none (no repository was read). Every claim is a doc fact; the Q lines below are the evidence.
Measured numbers: the docs state limits, caps and defaults. None reports a measured token saving for any feature.
Partly read: file-checkpointing.md (headings only), cost-tracking.md and hooks-level text (only the lines cited).

## What exists

| # | name | replaces or avoids | surface | mechanism | measured effect | evidence |
|---|---|---|---|---|---|---|
| 1 | headless run `claude -p` | a human driving a terminal | CLI `-p`, `--output-format text/json/stream-json` | one prompt, one process; json gives one result object with `result`, `session_id`, `total_cost_usd`, `usage`, `num_turns` | not measured | A |
| 2 | `--json-schema` structured output | parsing free text for fields | CLI `--output-format json --json-schema` | output in `structured_output`; absent if the run ends without valid output | not measured | A |
| 3 | `system/init` event | checking that plugins and MCP servers loaded | `stream-json` first event | `plugins`, `plugin_errors`, `mcp_servers`, `mcp_server_errors` | not measured | A |
| 4 | `system/api_retry` event | watching retries silently | `stream-json` | `attempt`, `max_retries`, `retry_delay_ms`, `error_status`, `error` category | not measured | A |
| 5 | `stream_event` deltas | waiting for a full answer | `--include-partial-messages` | raw API streaming events; `message_delta` carries stop reason and usage | not measured | B |
| 6 | `parent_tool_use_id` | rebuilding which subagent produced which output | `stream-json` | subagent messages carry the ID of the Agent or Skill tool call that started them | not measured | A |
| 7 | `--continue`, `--resume <id or .jsonl>`, `--fork-session`, `/branch` | re-sending earlier context | CLI and `/branch` | continue from transcript; fork copies it under a new ID | not measured | C |
| 8 | JSONL transcript under `~/.claude/projects/` | a learner needing past session data | file on disk | one JSON object per line: messages, tool use and results, request records, metadata; format internal | not measured | C |
| 9 | `/rewind` (Esc Esc), checkpoints | undoing edits by hand | interactive | restore code, conversation, or both; summarize from or up to a point | not measured | D |
| 10 | `/btw` side question | a detour turn in the main thread | interactive overlay | answers from full context, no tools, no history entry | not measured | E |
| 11 | `--max-turns`, `--max-budget-usd` (SDK `maxTurns`, `maxBudgetUsd`) | runaway loops and spend | CLI and SDK options | result subtypes `error_max_turns`, `error_max_budget_usd` | not measured | F |
| 12 | `--bare` | hooks, `.mcp.json` auto-connect, reminders, background tasks | CLI `--bare` | skips project hooks and `.mcp.json`; needs `ANTHROPIC_API_KEY` | not measured | G |
| 13 | background wait at `-p` exit | a run ending before its background work | `-p` run | waits for background commands, subagents, workflows, monitors; 10-minute idle cap | not measured | G |
| 14 | cross-session messaging (`ListAgents`, `SendMessage`) | copy-paste between terminals | per-session inbox Unix socket | plain text, read between tool calls or as a new turn | not measured | H |
| 15 | `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_MESSAGING_TOKEN` | a hook or script posting into a live session | Unix socket; first line `{"type":"auth","token":...}` | a session's own child processes can post back, under the same inbound controls | not measured | H |
| 16 | `notify_when_idle` | polling a long session | `SendMessage` input | one notice when the watched session next goes idle or exits; dropped after 12 h | not measured | H |
| 17 | channels (MCP server with `claude/channel`) | polling for CI or chat events | MCP stdio, `notifications/claude/channel` | pushes `<channel>` events into an open session; optional reply tool | not measured | I |
| 18 | channel permission relay | being at the terminal to approve tools | `claude/channel/permission`, `notifications/claude/channel/permission_request` | forwards tool approval prompts to a remote channel | not measured | I |
| 19 | OpenTelemetry export | hand-built token logs | OTLP from the CLI child process | spans per request and tool run; metrics for tokens and cost; `claude_code.*` log events | not measured | J |
| 20 | `turn.step` and `turn.complete` mod hooks | a log line per request; cache-hit tracking | mod hook on the turn | `result.usage` per request with cache read and write counts; `turn.complete` gives turn totals | not measured | J |
| 21 | dynamic workflows | the orchestrator holding loops and results in its context | `.claude/workflows/*.js`, `agent()`, `pipeline()`, `parallel()` | JS script runs many subagents; only the final answer enters Claude's context; optional `schema` per agent | not measured; docs say more tokens than a conversation | K |
| 22 | agent teams | (costs more) | `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` | separate Claude instances with a shared task list; interactive only | not measured; docs say higher | L |
| 23 | `/loop`, `CronCreate`, `CronList`, `CronDelete` | a human re-running a check | in-session scheduled tasks | fixed cron, or self-paced delay of 1 minute to 1 hour; up to 50 per session; expire 30 days after start | not measured | M |
| 24 | cloud scheduled tasks | the laptop being open | cloud, `/schedule` | saved prompt, repos, connectors; fires on schedule, HTTP POST, or GitHub event | not measured | M |
| 25 | MCP tool search (deferral) | MCP schemas in every request | `ToolSearch` | schemas load on demand; `auto` defers while definitions total under 10% of context | not measured | N |
| 26 | MCP output limits | huge tool output in context | env `MAX_MCP_OUTPUT_TOKENS` | warning at 10,000 tokens; default maximum 25,000 | not measured | N |
| 27 | in-process SDK MCP server (`createSdkMcpServer`) | a separate process for simple tools | SDK | runs inside the application; handler errors become error results | not measured | O |
| 28 | `SessionStore` adapter (SDK) | local-only transcripts | SDK `sessionStore` | `append` after each batch; `load` before resume | not measured | P |
| 29 | worktrees (`--worktree`, `EnterWorktree`) | parallel sessions colliding in one tree | CLI and tool | separate git worktree under `.claude/worktrees/`; unnamed clean sessions remove theirs on exit | not measured | Q |
| 30 | usage-limit wait (`autoContinueAtUsageLimit`) | a stalled run at the limit | interactive and workflows | run pauses and resumes after reset, while the app is open | not measured | K |

## Evidence

Group A (headless.md, sessions.md)

Q| <mirror>/cc/headless.md | `stream-json`: newline-delimited JSON for real-time streaming
Q| <mirror>/cc/headless.md | or `--resume` with a session ID to continue a specific conversation.
Q| <mirror>/cc/headless.md | A successful `result` message holds any final response text, the running cost total, and session metadata.
Q| <mirror>/cc/headless.md | The response includes metadata about the request (session ID, usage, etc.) with the structured output in the `structured_output` field.
Q| <mirror>/cc/headless.md | If a run ends without valid structured output, for example because Claude declined the request, the response has no `structured_output` field.
Q| <mirror>/cc/headless.md | The `system/init` event reports session metadata including the model, tools, MCP servers, and loaded plugins.
Q| <mirror>/cc/headless.md | When you redirect stderr, or when a program such as a CI runner or an SDK host captures it, Claude Code prints no warning.
Q| <mirror>/cc/headless.md | It reports the skipped entries only in the `mcp_server_errors` field.
Q| <mirror>/cc/headless.md | `attempt` | integer | current attempt number, starting at 1
Q| <mirror>/cc/headless.md | When an API request fails with a retryable error, Claude Code emits a `system/api_retry` event before retrying.
Q| <mirror>/cc/headless.md | In `parent_tool_use_id`, the nested subagent's messages carry the ID of the Agent or Skill tool call that started it, so you can rebuild the full nesting tree by following those IDs.
Q| <mirror>/cc/headless.md | A forked skill that you start by passing `/<skill-name>` as the prompt has no tool call, so its messages carry a `forked-command-` value instead
Q| <mirror>/cc/headless.md | If your program reads the stream slowly, Claude Code waits up to 30 seconds for queued output to drain before exiting.
Q| <mirror>/cc/headless.md | With `--output-format stream-json`, denials appear as `permission_denied` system messages, and the final result message lists them in `permission_denials`.
Q| <mirror>/cc/headless.md | In place of the session ID, you can pass `--resume` the absolute path to a session's `.jsonl`
Q| <mirror>/cc/headless.md | If you haven't set an auto-compact window, `claude -p` and Agent SDK sessions use `auto`, a size that Anthropic tunes per model.
Q| <mirror>/cc/headless.md | Piped stdin is capped at 10MB. If you exceed the cap, Claude Code exits with a clear error and a non-zero status.
Q| <mirror>/cc/headless.md | cat build-error.txt | claude -p 'concisely explain the root cause of this build error' > output.txt
Q| <mirror>/cc/sessions.md | Flags that limit or rewind the run, such as `--max-turns` or `--max-budget-usd`
Q| <mirror>/cc/sessions.md | Claude Code doesn't open the session when the command line has any of these:
Q| <mirror>/cc/sessions.md | Add `--fork-session` to resume a copy of the conversation instead.

Group B (streaming-output.md)

Q| <mirror>/cc/streaming-output.md | Message-level updates (stop reason, usage)
Q| <mirror>/cc/streaming-output.md | Claude Code emits an `AssistantMessage` as each non-empty content block completes, so a response with a text block and a tool call yields two `AssistantMessage` objects.
Q| <mirror>/cc/streaming-output.md | Stream events are emitted for the main session only; token-level deltas from subagents aren't forwarded.
Q| <mirror>/cc/streaming-output.md | If a stream is cut off mid-message, you still receive that message's `message_stop` before the turn ends.

Group C (sessions.md, session-storage.md, how-claude-code-works.md)

Q| <mirror>/cc/sessions.md | By default, Claude Code stores transcripts as JSONL at `~/.claude/projects/<project>/<session-id>.jsonl`,
Q| <mirror>/cc/sessions.md | Each line is a JSON object: a message, a tool use or result, a record of a request Claude Code sent the model, or a metadata entry.
Q| <mirror>/cc/sessions.md | The entry format is internal to Claude Code and changes between versions, so scripts that parse these files directly can break on any release.
Q| <mirror>/cc/sessions.md | If you resume the same session in two terminals or two `claude -p` runs at the same time, both write to one transcript.
Q| <mirror>/cc/sessions.md | messages from one of them can be missing.
Q| <mirror>/cc/sessions.md | If you fork into a separate process with `--fork-session`, the new process starts without them
Q| <mirror>/cc/sessions.md | Sessions created with `/branch` or `--fork-session` get their own session IDs and appear as separate rows.
Q| <mirror>/cc/sessions.md | Suppress writes for one non-interactive run
Q| <mirror>/cc/sessions.md | its estimate is the share of your 5-hour usage limit that the saved conversation alone would use
Q| <mirror>/cc/sessions.md | Background Bash and monitor tasks aren't restored.
Q| <mirror>/cc/session-storage.md | By default, the SDK writes session transcripts to JSONL files under `~/.claude/projects/` on the local filesystem.
Q| <mirror>/cc/session-storage.md | `getSessionMessages({ sessionStore })` returns the linked message chain the agent would see on resume.
Q| <mirror>/cc/how-claude-code-works.md | Each message, tool use, and result is written to a plaintext JSONL file under `~/.claude/projects/`

Group D (checkpointing.md)

Q| <mirror>/cc/checkpointing.md | Every prompt you send that starts a turn creates a new checkpoint
Q| <mirror>/cc/checkpointing.md | Claude Code keeps file snapshots for the 100 most recent checkpoints in a session.
Q| <mirror>/cc/checkpointing.md | by default about 30 days after the session last saved one
Q| <mirror>/cc/checkpointing.md | Once Claude has edited a file with its file editing tools in your conversation, `/rewind` undoes changes that Bash commands make to that file afterward.
Q| <mirror>/cc/checkpointing.md | rewinding restores only the files Claude had already edited in your conversation
Q| <mirror>/cc/checkpointing.md | If Claude used its file editing tools on a file in your conversation, restoring code can discard changes you or another session made to that file after the selected checkpoint.
Q| <mirror>/cc/checkpointing.md | Checkpointing doesn't rewind symlinked or hard-linked files.
Q| <mirror>/cc/checkpointing.md | Summarizing doesn't change files on disk, and the original messages stay in the session transcript, so Claude can still reference the details.

Group E (interactive-mode.md)

Q| <mirror>/cc/interactive-mode.md | The side question runs independently and doesn't interrupt the main turn.
Q| <mirror>/cc/interactive-mode.md | without adding to the conversation history
Q| <mirror>/cc/interactive-mode.md | Use `/btw` to ask about what Claude already knows from this session; use a subagent to go find out something new.
Q| <mirror>/cc/interactive-mode.md | Claude Code queues the message instead of interrupting the turn

Group F (agent-loop.md, cost-tracking.md)

Q| <mirror>/cc/agent-loop.md | You can cap the loop with `max_turns` / `maxTurns`.
Q| <mirror>/cc/agent-loop.md | You can also use `max_budget_usd` / `maxBudgetUsd` to cap turns based on a spend threshold.
Q| <mirror>/cc/agent-loop.md | Hit the `maxTurns` limit before finishing
Q| <mirror>/cc/agent-loop.md | All result subtypes carry `total_cost_usd`, `usage`, `num_turns`, and `session_id` so you can track cost and resume even after errors.
Q| <mirror>/cc/agent-loop.md | The `usage` field covers only the main agent loop.
Q| <mirror>/cc/agent-loop.md | After a session crash, the final result is an `error_during_execution` whose cost fields may be zeroed
Q| <mirror>/cc/agent-loop.md | Context accumulates across turns, so longer sessions with many tool calls build up significantly more context than short ones.
Q| <mirror>/cc/agent-loop.md | for agents that only need to read files or list directories. This reduces token usage and cost.
Q| <mirror>/cc/cost-tracking.md | Use `modelUsage`, or `model_usage` in Python, for whole-tree token accounting; the `usage` field undercounts as soon as nesting occurs.
Q| <mirror>/cc/cost-tracking.md | `usage` leaves out the response that crossed the budget, while `total_cost_usd` and `modelUsage` include it.
Q| <mirror>/cc/cost-tracking.md | Track these separately from `input_tokens` to understand caching savings.

Group G (headless.md: bare mode and background wait)

Q| <mirror>/cc/headless.md | Without `--bare`, a `-p` session runs the hooks in a project's `.claude/settings.json` and connects the servers in its `.mcp.json`, even in a folder you've never trusted.
Q| <mirror>/cc/headless.md | Hooks still don't run in bare mode when you pass them with `--settings`
Q| <mirror>/cc/headless.md | `--bare` is the recommended mode for scripted and SDK calls that don't need hooks
Q| <mirror>/cc/headless.md | In bare mode, Claude Code never reads OAuth credentials or the system keychain.
Q| <mirror>/cc/headless.md | The run waits for background work such as background commands, subagents and workflows
Q| <mirror>/cc/headless.md | Claude Code stops whatever is still running after 10 minutes of continuous idle waiting by default and drops its partial result.
Q| <mirror>/cc/headless.md | To raise the default timeout above the command's run time, set
Q| <mirror>/cc/headless.md | a `claude -p` run can exit with code 0 before the command finishes
Q| <mirror>/cc/headless.md | If the working directory of a `claude -p` or Agent SDK session is deleted mid-session, the session keeps running.

Group H (cross-session-messaging.md)

Q| <mirror>/cc/cross-session-messaging.md | Over a per-session socket on macOS and Linux, or a per-session named pipe on native Windows, never through Anthropic servers
Q| <mirror>/cc/cross-session-messaging.md | Claude sees the mention as written and Claude Code attaches nothing
Q| <mirror>/cc/cross-session-messaging.md | Plain text only**: Claude sends only plain text across sessions.
Q| <mirror>/cc/cross-session-messaging.md | The receiving Claude reads the message between tool calls during an active turn.
Q| <mirror>/cc/cross-session-messaging.md | a message from another session never counts as your consent, so it can't answer a pending permission prompt on your behalf.
Q| <mirror>/cc/cross-session-messaging.md | a command in the message's text, such as `/compact`, arrives as plain text. Claude Code never executes it.
Q| <mirror>/cc/cross-session-messaging.md | Claude Code binds an inbox socket for each session with cross-session messaging enabled, where other sessions on the machine deliver messages.
Q| <mirror>/cc/cross-session-messaging.md | so a long-running `-p` worker can receive messages and appears in the listing
Q| <mirror>/cc/cross-session-messaging.md | A script posting to its own session's socket can send
Q| <mirror>/cc/cross-session-messaging.md | On macOS and Linux, Claude Code restricts the socket to your operating-system user.
Q| <mirror>/cc/cross-session-messaging.md | Claude subscribes with the `SendMessage` tool's `notify_when_idle` input
Q| <mirror>/cc/cross-session-messaging.md | On its own, Claude Code subscribes without starting a turn or spending tokens in the watched session, and sends the notice right away if that session is already idle.
Q| <mirror>/cc/cross-session-messaging.md | If no notice arrives within 12 hours, Claude Code drops the subscription and tells Claude, so it doesn't keep waiting.
Q| <mirror>/cc/cross-session-messaging.md | Claude Code refuses a message to a session on this machine once its serialized form passes about a million characters.
Q| <mirror>/cc/cross-session-messaging.md | rate-limits repeated messages per sender, drops identical repeats arriving within a short window, and queues at most 50 accepted messages for Claude to read
Q| <mirror>/cc/cross-session-messaging.md | two sessions that answer each other slowly enough not to be throttled can exchange thousands of messages without a prompt from you
Q| <mirror>/cc/cross-session-messaging.md | With this in place, Claude Code still binds each session's inbox socket, but drops every message that arrives on it without delivering anything to Claude.

Group I (channels.md, channels-reference.md)

Q| <mirror>/cc/channels.md | A channel is an MCP server that pushes events into your running Claude Code session
Q| <mirror>/cc/channels.md | Events only arrive while the session is open, so for an always-on setup you run Claude in a background process or persistent terminal.
Q| <mirror>/cc/channels.md | When Claude replies through a channel, you see the inbound message in your terminal but not the reply text.
Q| <mirror>/cc/channels-reference.md | During the research preview, custom channels aren't on the
Q| <mirror>/cc/channels-reference.md | Declare the `claude/channel` capability so Claude Code registers a notification listener
Q| <mirror>/cc/channels-reference.md | Your server emits `notifications/claude/channel` with two params:
Q| <mirror>/cc/channels-reference.md | Each entry becomes an attribute on the `<channel>` tag for routing context like chat ID
Q| <mirror>/cc/channels-reference.md | Keys containing hyphens or other characters are silently dropped.
Q| <mirror>/cc/channels-reference.md | When declared, Claude Code forwards tool approval prompts to your channel so you can approve or deny them remotely.
Q| <mirror>/cc/channels-reference.md | An ungated channel is a prompt injection vector. Anyone who can reach your endpoint can put text in front of Claude.
Q| <mirror>/cc/channels-reference.md | Gate on the sender's identity, not the chat or room identity
Q| <mirror>/cc/channels-reference.md | because anyone who can reply through your channel can approve or deny tool use in your session
Q| <mirror>/cc/channels-reference.md | The outbound notification from Claude Code is `notifications/claude/channel/permission_request`.

Group J (observability.md, events.md)

Q| <mirror>/cc/observability.md | The Agent SDK runs the Claude Code CLI as a child process and communicates with it over a local pipe.
Q| <mirror>/cc/observability.md | Telemetry is structural by default. Durations, model names, and tool names are recorded on every span
Q| <mirror>/cc/observability.md | By default, metrics export every 60 seconds and traces and logs export every 5 seconds.
Q| <mirror>/cc/observability.md | Spans carry a `session.id` attribute by default.
Q| <mirror>/cc/observability.md | These events export as log records named with a `claude_code.` prefix
Q| <mirror>/cc/events.md | Write a `turn.step` hook as an async generator, because the event streams.
Q| <mirror>/cc/events.md | Claude Code is about to send one request to the model
Q| <mirror>/cc/events.md | `e.reason` is `answer`, `aborted`, `refusal`, or `error`.
Q| <mirror>/cc/events.md | After each request finishes, a dim line in the transcript gives the number of tokens read from the cache and the number written to it.
Q| <mirror>/cc/events.md | `result.usage` holds the token counts the Claude API reports for a request, plus the `model` that answered
Q| <mirror>/cc/events.md | Claude Code doesn't run these calls, so no `tool.call` or `tool.check` hook fires for them.

Group K (workflows.md)

Q| <mirror>/cc/workflows.md | A workflow script holds the loop, the branching, and the intermediate results itself, so Claude's context holds only the final answer.
Q| <mirror>/cc/workflows.md | `agent()` spawns one subagent, `pipeline()` runs one per item in a list
Q| <mirror>/cc/workflows.md | If you pass a `schema` on an `agent()` call, that subagent returns JSON matching the shape instead of prose.
Q| <mirror>/cc/workflows.md | when it can prove the schema contradicts itself, the call fails with an error naming the contradiction
Q| <mirror>/cc/workflows.md | If the subagent's output still fails validation after five attempts, the call fails with an error that includes the last validation failure.
Q| <mirror>/cc/workflows.md | Two agents that run with the same model, effort level, agent type, tools, output schema, and working directory build the same tools-and-system-prompt prefix
Q| <mirror>/cc/workflows.md | its cache holds for five minutes by default, including on a Claude subscription
Q| <mirror>/cc/workflows.md | The API bills 1-hour cache writes at a higher rate.
Q| <mirror>/cc/workflows.md | Claude Code picks each workflow agent's model in the same
Q| <mirror>/cc/workflows.md | Up to 4,096 items in a single `parallel()` or `pipeline()` call
Q| <mirror>/cc/workflows.md | A workflow spawns many agents, so a single run can use meaningfully more tokens than working through the same task in conversation.
Q| <mirror>/cc/workflows.md | When a workflow schedules more than 25 agents, or its projected token total passes 1.5 million
Q| <mirror>/cc/workflows.md | continues after 3:45 PM if the app stays open
Q| <mirror>/cc/workflows.md | the same setting that lets the session itself

Group L (agent-teams.md)

Q| <mirror>/cc/agent-teams.md | Agent teams add coordination overhead and use significantly more tokens than a single session.
Q| <mirror>/cc/agent-teams.md | Higher: each teammate is a separate Claude instance
Q| <mirror>/cc/agent-teams.md | with the `-p` flag, including Agent SDK sessions, Claude doesn't spawn teammates

Group M (scheduled-tasks.md, routines.md)

Q| <mirror>/cc/scheduled-tasks.md | After each iteration it picks a delay between one minute and one hour based on what it observed
Q| <mirror>/cc/scheduled-tasks.md | A session can hold up to 50 scheduled tasks at once.
Q| <mirror>/cc/scheduled-tasks.md | A loop you don't cancel ends [30 days after you start it]
Q| <mirror>/cc/scheduled-tasks.md | Monitor runs a background script and streams each output line back, which avoids polling altogether
Q| <mirror>/cc/scheduled-tasks.md | is often more token-efficient and responsive than re-running a prompt on an interval
Q| <mirror>/cc/routines.md | A cloud scheduled task, formerly a routine, is a saved Claude Code configuration: a prompt, one or more repositories
Q| <mirror>/cc/routines.md | trigger on demand by sending an HTTP POST to the task's own endpoint with a bearer token

Group N (mcp.md, how-claude-code-works.md)

Q| <mirror>/cc/mcp.md | With tool search enabled, when a server finishes connecting while Claude is working, Claude Code lists the server's tool names to Claude on its next request in the same turn.
Q| <mirror>/cc/mcp.md | Threshold mode. Tools that would otherwise be deferred load upfront while their definitions total under 10% of the context window.
Q| <mirror>/cc/mcp.md | Threshold mode with a custom percentage, where `N` is 0-100.
Q| <mirror>/cc/mcp.md | Default limit**: the default maximum is 25,000 tokens
Q| <mirror>/cc/mcp.md | you can adjust the maximum allowed MCP output tokens using the `MAX_MCP_OUTPUT_TOKENS` environment variable
Q| <mirror>/cc/mcp.md | when any MCP tool output exceeds a fixed 10,000 tokens
Q| <mirror>/cc/mcp.md | With tool search, Claude Code tells Claude which server failed and its connection error
Q| <mirror>/cc/mcp.md | Claude Code doesn't report failed server connections to Claude.
Q| <mirror>/cc/mcp.md | A `claude -p` or Agent SDK run has no `/mcp` panel, so Claude Code can't run the OAuth flow there.
Q| <mirror>/cc/how-claude-code-works.md | MCP tool definitions are deferred by default and loaded on demand via

Group O (custom-tools.md, worktrees.md)

Q| <mirror>/cc/custom-tools.md | The server runs in-process inside your application, not as a separate process.
Q| <mirror>/cc/custom-tools.md | A handler error doesn't stop the agent loop.
Q| <mirror>/cc/worktrees.md | for an unnamed session, Claude removes the worktree and its branch automatically
Q| <mirror>/cc/worktrees.md | Claude can switch directly to another one under `.claude/worktrees/`
Q| <mirror>/cc/worktrees.md | Non-interactive runs with `-p` have no exit prompt, so Claude doesn't clean up their worktrees

Group P (session-storage.md)

Q| <mirror>/cc/session-storage.md | If `append()` rejects, the SDK retries the batch up to two more times with a short backoff, for at most three attempts in total.
Q| <mirror>/cc/session-storage.md | If the batch still fails, the SDK logs the error, emits a `{ type: "system", subtype: "mirror_error" }` message into the iterator, drops the batch, and continues the query.
Q| <mirror>/cc/session-storage.md | A store outage doesn't interrupt the agent, since the subprocess writes locally first.

Group R (cli coverage check, no Q lines)

cli-reference.md in the mirror documents plugin and marketplace subcommands. A grep for `--output-format`, `--resume`, `--max-turns` and `--json-schema` in it returned no hit. The run flags are documented in headless.md, sessions.md and agent-loop.md, which the Q lines above cite.

## Mechanisms worth copying

1. Run capture with no model tokens. A wrapper runs `claude -p "<prompt>" --output-format json --json-schema '<schema>'` and reads `session_id`, `total_cost_usd`, `usage`, `num_turns`, `structured_output` (group A). It checks `structured_output` exists first, because a declined run has none. `session_id` is the documented handle for `--resume <id>` (group A).
2. Health gate on load. Read the first `system/init` event and fail the run on a non-empty `plugin_errors` or `mcp_server_errors` (group A). The docs say the warning is suppressed when stderr is redirected, so the JSON field is the only reliable signal. This is a zero-model-token check.
3. Subagent tree rebuild. Stream with `--include-partial-messages` and join messages by `parent_tool_use_id` to the tool call that started each run (group A, group B). The docs say subagent text is forwarded only with `--forward-subagent-text`, which lets you rebuild each run's transcript (group A, not quoted separately).
4. Cache telemetry without a backend. A `turn.step` mod hook reads `result.usage.cache_read_input_tokens` and `cache_creation_input_tokens` for every request, including subagents (`e.agentId` tells them apart) (group J). Cache counts also reach code through SDK result fields (group F).
5. Whole-tree accounting. Use `modelUsage` / `model_usage`, not `usage`, when subagents run (group F). `total_cost_usd` includes the response that crossed a budget; `usage` does not (group F).
6. Crash recovery. After `error_during_execution`, totals may be zero, so keep earlier results and recover from them (group F).
7. Pipe into a live session. Messages are plain text over a per-session Unix socket, restricted to the same OS user. A session's own child processes can post back, and a script can authenticate with `CLAUDE_CODE_MESSAGING_TOKEN` (group H). This is a documented tunnel for code to inject text into a running session, under the same inbound controls.
8. Notice instead of poll. `SendMessage` with `notify_when_idle` gives one notice when a watched session goes idle or exits, without starting a turn in it (group H). It expires after 12 hours.
9. Channel as a push pipe. An MCP stdio server declares `claude/channel`, emits `notifications/claude/channel` with `content` and `meta`; each `meta` entry becomes an attribute on the `<channel>` tag, and hyphenated keys are dropped (group I). Gate on the sender id, not the room id (group I).
10. Cheap wake-up. Monitor streams output lines from a background script and is "more token-efficient" than re-running a prompt on an interval (group M).
11. Schema pre-check. The runtime rejects a schema that contradicts itself before the subagent starts, and retries output validation up to five times (group K).
12. Tool deferral as a budget. `auto:N` keeps tool schemas out of context while they total under N% of the window (group N). `MAX_MCP_OUTPUT_TOKENS` caps tool output, with a warning at 10,000 tokens (group N).
13. Shared cache across workflow agents. Agents with the same model, effort, type, tools, output schema and working directory share a prefix cache. `subagentPromptCacheTtl` set to `1h` lengthens the 5-minute default at a higher write rate (group K).

## Limits and traps

- The transcript format is internal and may change between versions (group C). Prefer the JSON result, `stream-json`, or SDK `getSessionMessages`, which returns the post-compaction chain, not raw history (group C; session-storage.md, SDK side).
- Two writers on one transcript lose messages (group C). Use `--fork-session` for each concurrent run.
- Without `--bare`, `-p` runs project hooks and `.mcp.json` with no trust prompt. `--bare` also disables hooks, even when passed with `--settings` (group G). A lace that relies on hooks must not use `--bare`.
- `-p` waits up to 10 minutes idle for background work, then drops the partial result (group G). A subagent command moved to the background can make a `-p` run exit 0 early; raise `BASH_DEFAULT_TIMEOUT_MS` (group G).
- `--continue` or `--resume` with `-p` can open a running background session instead of resuming, then exit 1 when output or limit flags are present (sessions.md:29-42; the line-33 Q in group A covers the list of blocking flags).
- Rewind does not undo Bash-only edits, subagent edits (except foreground forked skills), symlinked files, or another session's edits to the same file (group D). It covers the last 100 checkpoints only.
- Messages are plain text; slash commands arrive inert; a message cannot approve a permission (group H). Two slow sessions can exchange thousands of messages with no prompt (group H). Same-machine size cap about one million characters (group H).
- Channels are a research preview; custom channels are not on the approved allowlist and need the development flag (group I). An ungated channel is a prompt-injection path (group I).
- Workflows: up to 4,096 items per `parallel()` or `pipeline()`; more than 25 agents or 1.5 million projected tokens shows a `Large workflow` warning (group K). A run pauses at a usage limit and needs the app open (group K).
- Agent teams do not spawn in `-p` or SDK runs (group L) and cost more than subagents (group L).
- SDK `SessionStore` appends are best-effort: three attempts, then the batch is dropped with a `mirror_error` message (group P).
- MCP: a server that fails to connect is reported to Claude only when tool search is on (group N). With tool search, schemas are deferred, so MCP tool tokens cannot be counted from the system prompt alone (group N).
- Measured savings: none in these docs. "Lower effort ... reduces token usage and cost" and "significantly more tokens" are qualitative (groups F and L).

## Gaps for the lace

1. No code turns a finished transcript into per-turn token totals. Idea: a stdlib reader over the JSONL that keys on entry `type` and `parent_tool_use_id`, tolerates unknown entry types, and sums `usage` fields per turn with no model call. Risk: format drift (group C), so pin with a version check.
2. Cache-hit telemetry exists only through a mod hook or OTLP export. Idea: a `turn.step` hook writes `cache_read / (input + cache_read + cache_creation)` per request to a local file; a cold ratio right after a prompt edit flags a cache break. Needs a mod plugin (group J; events.md states the hook streams).
3. The `system/init` health gate is not wired to session start. Idea: the `-p` wrapper reads the first event and refuses to continue on plugin or MCP errors (group A).
4. No code shares a finding between two live sessions without a model turn. Idea: a kernel posts a one-sentence note through the inbox socket. The docs say plain text only, and the receiving model still spends a turn to read it (group H).
5. No code tells the lace a long run finished without polling. Idea: `notify_when_idle` from a sibling session (group H), or a Monitor watch on a log file (group M), in place of a polling loop.
6. Rewind cannot restore subagent edits. Idea: snapshot git state before each workflow stage and restore on failure (group D).
7. No code enforces spend across a multi-run lace. `--max-budget-usd` is per run (group F). Idea: the wrapper sums `total_cost_usd` over runs and refuses the next `claude -p` once the sum passes a cap; it cannot stop an in-flight run except through the cap flag.
8. Cost split by model has no code. Idea: read `model_usage` (group F) and route cheap steps to a smaller model. The docs give no saving figure, so measure before claiming one.
9. No per-turn context-size signal. Idea: count JSONL bytes per turn as a proxy and suggest `/compact` or a fresh session at a threshold. Not validated against the real window (group F).
10. Workflow prompt-cache TTL is 5 minutes by default (group K). Idea: set `subagentPromptCacheTtl` to `1h` only for stages that repeat within an hour, since 1-hour writes cost more.
11. Permission relay through a channel could approve routine prompts from a phone. The docs say anyone who can reply can approve tool use, so a sender gate is mandatory (group I).
12. file-checkpointing.md (SDK side, 678 lines) was read only as headings. NOT IN CONTEXT for its API. Open question: does SDK checkpointing expose per-message snapshot IDs a lace could use?

## Surprises

- The mirror's cli-reference.md has no run flags; they live in headless.md, sessions.md and agent-loop.md.
- `-p` with `--resume` can redirect into a background session, and then exits 1 when output or limit flags are present (sessions.md:29-42).
- Cross-session messages cannot approve permissions, and a `/compact` sent by another session is plain text (group H).
- The vendor documents the lace's own mechanism: dynamic workflows keep loops and intermediate results out of Claude's context, so only the final answer enters it (group K).
