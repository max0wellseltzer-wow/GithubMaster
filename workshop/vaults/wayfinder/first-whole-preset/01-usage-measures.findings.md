# Ticket 01 findings: ways to measure Claude usage, 2026-11-22

[V] = checked on a primary page or by a run on this PC that day. [S] = search summary of a primary page, not
opened in full. UNVERIFIED = not confirmed. "Here" means this PC, Claude Code 2.1.327, logged in on a
subscription (`oauthAccount.billingType` = `stripe_subscription`) [V]. No `ANTHROPIC_ADMIN_KEY` or
`ANTHROPIC_API_KEY` is set, and telemetry is off [V].

## Sources read

- A run on this PC: `claude -p "say ok" --model haiku --output-format json --no-session-persistence` [V]
- Transcripts in `~/.claude/projects/*/*.jsonl` (the newest 40) and `.../subagents/*.jsonl` [V]
- `claude plugin details caveman` [V]
- code.claude.com/docs/en/monitoring-usage, /costs, /statusline, /plugins/measure, /agent-sdk/cost-tracking [S]
- platform.claude.com/docs/en/manage-claude/usage-cost-api and /claude-code-analytics-api [S]

## One run's JSON (`claude -p --output-format json`)

These fields came back from one run [V]:

- **Tokens:** `usage.input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`
  (split into `ephemeral_5m` and `ephemeral_1h`), `output_tokens_details.thinking_tokens` and
  `server_tool_use` (web searches and fetches).
- **Per model:** `modelUsage` gives the same counts plus `costUSD` and `contextWindow`.
- **Cost:** `total_cost_usd`. Here it is `costBasis: "list"`: the list price, not what the subscription is billed.
- **Time:** `duration_ms`, `duration_api_ms`, `ttft_ms` and `time_to_request_phases_ms`. That last one has
  `input_hooks`: 8,489 ms of the 17,248 ms run went to hooks before the request was sent.
- **Counts:** `num_turns`, `permission_denials`, `safety_stops` and `subagent_stats` (spawned, completed,
  failed, killed, refused, `by_type`).
- **Outcome:** `is_error`, `terminal_reason`, `stop_reason`.

The startup context alone was 51,561 tokens in (5,224 read from cache plus 46,335 written to it) for a
two-word answer [V].

## The measures

| Measure | What it counts | How it is read | Works here? | How exact |
|---|---|---|---|---|
| Input, output, cache-read and cache-write tokens | tokens per API call, by type and model | `-p` JSON; transcript `message.usage` per assistant line; OpenTelemetry metric `claude_code.token.usage` | yes, by JSON and transcript [V]; OpenTelemetry once `CLAUDE_CODE_ENABLE_TELEMETRY=1` and an exporter are set [S] | exact as the API reports them |
| Cost | dollars at list price | `total_cost_usd`; transcript `cost-state.totalCostUSD`; `claude_code.cost.usage`; `/cost` | yes [V]; on a subscription it is a price, not money spent | the docs call the OpenTelemetry cost an approximation [S] |
| Subscription usage share | % of the rolling 5-hour and 7-day limits | five ways, below ("The plan meter, five ways") | the status line feed is interactive only: a statusLine never runs in `-p` (seen live 2026-11-24, CLI 2.1.331); `~/.claude/statusline.py` does not record it [V] | the unit differs by way: a fraction 0-1, a percent 0-100, a whole percent, one decimal; shared with every other session on the account, so it needs one session at a time |
| Turns and tool calls | model turns; calls per tool | `num_turns`; tool_use blocks in the transcript; `tools-used` lines | yes [V] | exact |
| Wall time | clock time, API time, tool time, hook time | `duration_ms`, `duration_api_ms`; `cost-state.totalDuration`, `totalToolDuration`; `time_to_request_phases_ms.input_hooks` | yes [V] | ms, but noisy run to run |
| Compactions and context fill | how often context was compacted; how full it is | transcript `system` lines with subtype `compact_boundary` (9 in the 40 newest transcripts); status line `context_window.used_percentage`, which counts input tokens only | yes [V] / [S] | exact count; the % is null early in a session [S] |
| Subagent spend | tokens and outcomes of subagents | `subagent_stats` in `-p` JSON; `subagents/*.jsonl` (1,290 here); the OpenTelemetry attributes per agent | yes [V] | exact per file |
| Re-reads and redone work | the same file read twice; edits undone; retries | counted from the transcript: the same `Read` path and range, the same `Bash` command, `file-history-delta` | the data is there [V]; no tool counts it yet | exact once the rule for a repeat is defined |
| Max's prompts per finished task | the human's interventions | transcript `user` lines with `promptSource` or `origin` from a person, not a tool result | yes [V] (the fields exist; which value means a typed prompt is UNVERIFIED) | exact |
| Finished right | whether the task was done correctly | a check script per task (tests pass, file is there); Max's judgment; a judge model | not built; `is_error` only says the run did not crash | as good as the check |
| Always-on cost of a plugin | tokens its skill and agent lists add to every session | `claude plugin details <name>` ("Projected token cost"); `/skill-doctor` for skills never used | yes [V] | the docs call it an estimate; hooks and MCP servers get no figure [S] |
| Organisation reports | daily tokens, cost, sessions and commits per user | Admin API `/v1/organizations/usage_report/messages`, `cost_report`, `usage_report/claude_code`; the newer `/analytics/...` | no: no Admin key here, and they serve API organisations [V]/[S] | daily buckets only [S] |

## Measures not in the ticket

- **Cache hit rate:** cache-read ÷ (cache-read + cache-write + input). A cache miss writes the cache again and
  costs about 1.25× (5-minute cache) or 2× (1-hour cache) of input [S]. Here the 1-hour cache is in use [V].
- **Startup cost:** the tokens in before the first word (51.5K above), hook ms before the first request, and
  bytes of hook `additionalContext` (`hookAdditionalContext` in the transcript) [V].
- **Hook cost per event:** `hookInfos`, `hookCount` and `hookErrors` on transcript lines; the upkeep vault's
  `hook_time.py` reads these.
- **Who caused the spend:** `attributionSkill`, `attributionPlugin`, `attributionMcpServer` and
  `attributionMcpTool` on transcript lines [V]. The OpenTelemetry metrics carry skill, plugin and agent too [S].
- **Lines changed:** `cost-state.totalLinesAdded` and `totalLinesRemoved` [V], giving usage per line kept.
- **Thinking tokens and effort:** `thinking_tokens`, `effort` and `perTurnEffort` [V].
- **API errors and retries:** `system` subtype `api_error` (12 in the 40 newest) and `totalAPIDurationWithoutRetries` [V].
- **Permission denials:** a refused call is a wasted turn: `permission_denials` [V].
- **Orientation cost after `/clear` or a new session:** the tokens spent before the first useful edit. This is
  the key measure for a long project and is countable from the transcript.
- **Output read by the model:** bytes of tool results going into context. RTK and the output caps act on this.
- **Usage per finished task over time:** the same task at hour 1 and at hour N of a project, to see whether
  memory structures keep the cost flat.

## The plan meter, five ways (2026-11-24, CLI 2.1.331, the binary /opt/claude-code/bin/claude)

The CLI that runs is the ELF binary; the npm `cli.js` under /opt/node22 is a stale 2.1.42 and misleads any grep
for keys (measured: its package.json). Each way below with its unit (probe note r15; probe files in the session
scratchpad's probe-r15/p1):

1. `rate_limit_event` in `--output-format stream-json`: `utilization` is a fraction 0-1 in 1-point steps; only
   `seven_day` arrives on this login, no `five_hour`. Costs a model call (seen live 2026-11-24; again 2026-11-28,
   CLI 2.1.332: seven_day 0.22). The bench's `plan_used` keeps only the last value of it.
2. Control request `get_usage` over `--input-format stream-json`: no model call, cost 0;
   `rate_limits.<window>.utilization` is a percent 0-100. Here `rate_limits` is null (not a subscription login;
   seen live). Marked experimental in the code (read).
3. `claude -p "/usage"`: no model call; on a subscription it prints "N% used", N a whole percent (Math.floor:
   read in code; this login prints only the cost block: seen live).
4. The status line input `rate_limits.<window>.used_percentage`: one decimal (read in code). A statusLine never
   runs in `-p` (seen live), so it serves interactive sessions only.
5. `~/.claude.json` key `cachedUsageUtilization`, the CLI's last fetch of the OAuth usage endpoint: free to read,
   as old as that fetch (read in code; absent here; not checked on Max's PC). Calling the endpoint itself needs
   Max's token: not done.

Every plan number from this container is a status only; the real readings are for Max's PC (not checked there).

## Limits

- On a subscription, dollar figures are list prices. The only true measure of plan use is the `rate_limits`
  percentage, which is coarse and shared by every session on the account.
- Runs are noisy. The same task needs several runs per setting; the earlier haiku runs used two.
- OpenTelemetry was not switched on, so its exact metric attributes are [S], not [V].
