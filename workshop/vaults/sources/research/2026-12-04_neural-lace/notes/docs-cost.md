# docs-cost: how Claude Code usage is counted and what the docs say reduces it

Scope: the cost, cache, compaction, thinking, effort, settings, env-var, statusline and pricing pages of the docs mirror. No bench run, no --selftest, nothing measured by this reader. "Measured" means a number the doc itself gives; the doc's sample numbers are flagged illustrative. Each claim cites an evidence tag in brackets, e.g. [cache-ttl]; the quotes for each tag are in the Evidence section at the end. All quotes are copied from the mirror files.

## What exists

| name | replaces or avoids | Claude Code event or command | mechanism in one line | measured effect | evidence |
|---|---|---|---|---|---|
| Automatic prompt cache | re-processing the whole history each turn | every API request, main and subagent | exact prefix match; tools, then system, then messages; new content appended at the end | not measured; doc gives price ratios only | [cache-mechanics] [api-cache] |
| Cache TTL controls (`promptCacheTtl`, `CLAUDE_CODE_PROMPT_CACHE_TTL`, `ENABLE_PROMPT_CACHING_1H`, `FORCE_PROMPT_CACHING_5M`, subagent TTL twins) | cold rebuild after an idle gap | per request bucket: main conversation vs everything else | 5m or 1h; precedence list; main conversation gets 1h by default only on a subscription within plan usage | not measured | [cache-ttl] |
| Cache stats (`/usage` "Prompt cache (main)"; statusline `prompt_cache`) | guessing about misses | `/usage`; statusline refresh | hit ratio, miss count, expected rebuilds, likely cause of last miss | not measured | [cache-ttl] [cache-stats] |
| Statusline context fields | guessing context size | statusline command JSON | `context_window.used_percentage`, `current_usage`, `exceeds_200k_tokens`, `rate_limits` | not measured | [statusline] |
| `/context` | guessing what loads at start | `/context` | live breakdown by category with suggestions | not measured | [context-load] |
| Auto-compaction and window controls (`autoCompactWindow`, `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, `DISABLE_AUTO_COMPACT`, `/autocompact`) | unbounded history | automatic at threshold | summary replaces history; lower window compacts earlier | not measured | [compaction] |
| Idle compaction (`idleCompaction`) | full re-read on return to an old session | runs when idle about an hour on the 1h TTL and context is at least 200,000 tokens | summarizes a long conversation before the next message | not measured | [compaction] |
| `/compact <focus>` and CLAUDE.md "Compact instructions" | summary keeping the wrong things | `/compact`; CLAUDE.md | focus text steers the summary | not measured | [cost-usage] |
| `/clear`, `/rewind` | stale history on every turn | commands | clear drops history; rewind truncates to an already-cached prefix | not measured | [cache-invalidation] |
| Subagents | large reads staying in the main context | Agent tool | separate context window; only the summary returns | doc sample: 9,890 tokens in its own window (illustrative) | [context-load] [cost-usage] |
| PreToolUse hook with `updatedInput` | verbose Bash output entering context | PreToolUse on Bash | rewrites the command (doc example appends a tail filter) before it runs | not measured | [hooks] |
| Skills | always-loaded CLAUDE.md text | skill invocation | body loads only on invocation; descriptions load at start | not measured | [cost-usage] [context-load] |
| MCP tool search (`ENABLE_TOOL_SEARCH`) | MCP tool definitions in every request | per request | tools deferred and loaded on demand; `auto:N` threshold | not measured; doc: 50 tools "can use 10-20K tokens" | [tool-search] |
| Output caps (`MAX_MCP_OUTPUT_TOKENS`, `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS`) | oversized tool results | every tool result | caps the result returned to the model; 25,000 tokens each by default | not measured | [env-vars] |
| Effort level (`CLAUDE_CODE_EFFORT_LEVEL`, `/effort`, `effortLevel`) | thinking and output tokens on easy steps | per request | adaptive reasoning; lower level thinks less | not measured | [thinking] [settings] |
| Thinking off (`alwaysThinkingEnabled`, `MAX_THINKING_TOKENS`, `CLAUDE_CODE_DISABLE_THINKING`) | thinking output | per request | off only where the model allows it | not measured | [thinking] [env-vars] |
| Model choice (`/model`, `CLAUDE_CODE_SUBAGENT_MODEL`, `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`) | expensive model on simple work | `/model`; subagent spawn | per-model price tiers; subagents can be pinned to one model | not measured | [cost-usage] [env-vars] |
| Fast mode (`/fast`, `fastMode`, `CLAUDE_CODE_DISABLE_FAST_MODE`) | nothing; it costs more | `/fast` | higher per-token price; separate cache | not measured | [fast-mode] [cache-invalidation] |
| Prompt suggestions (`promptSuggestionEnabled`, `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION`) | one extra request after each reply | after each response | short request that reuses the cache | not measured | [cost-usage] [settings] |
| Goal check-ins (`CLAUDE_CODE_GOAL_CHECKIN_MINUTES`) and cron kill switch (`CLAUDE_CODE_DISABLE_CRON`) | idle full-context turns | goal and scheduled-task timers | interval setting; zero value documented in env-vars (not quoted) | not measured | [cost-usage] [env-vars] |
| Startup context removal (`CLAUDE_CODE_DISABLE_CLAUDE_MDS`, `CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS`) | CLAUDE.md and git snapshot at start | session start | stops loading memory files, or the git status snapshot | not measured | [env-vars] |
| Minimal mode (`CLAUDE_CODE_SIMPLE`) | system prompt and tool set | session start | minimal system prompt; Bash, read and edit tools only | not measured | [env-vars] |
| Plugin cost preview (`claude plugin details`, measure.md) | unknown always-on plugin cost | shell, outside a session | lists tokens of skill, agent and command names and descriptions | estimate only, per doc | [plugins] |
| `/usage` plan breakdown | guessing what counts toward limits | `/usage` | attribution by skill, subagent, plugin, MCP server; recommendations for shares of 10% or more | not measured | [cost-usage] |
| OpenTelemetry token and cost metrics | org-wide visibility | exporter, per request | per-type token counts incl. cache read and creation; cost metric | not measured | [monitoring] |
| Auto-mode classifier server checks (`CLAUDE_CODE_AUTO_MODE_SERVER`) | classifier requests billed as tokens | auto mode | server checks no longer charged where eligible; `0` forces Claude Code's own classifier | not measured | [classifier] |
| Code Review | n/a (org cost) | Code Review runs | billed to usage credits; cost scales with review level and change size | not measured | [code-review] |
| Cache disable switches (`DISABLE_PROMPT_CACHING*`) | nothing; costs more | env | disables caching per model tier | n/a | [cache-ttl] [env-vars] |

## Mechanisms worth copying

M1. Read cache hit rate from fields the API already returns. Statusline JSON `current_usage` carries `cache_creation_input_tokens` and `cache_read_input_tokens` [statusline]. A high read-to-creation ratio means caching works [cache-stats]. `claude -p "hello" --output-format json` shows write TTLs under `usage.cache_creation` [cache-ttl]. A hook or statusline can compute hit rate per turn with no model call.

M2. Keep the prefix stable. A source file already read can be edited without a miss [cache-invalidation]. CLAUDE.md edits mid-session are not read until `/clear`, `/compact` or restart [cache-invalidation]. Adding or removing an always-loaded tool invalidates the cache [cache-invalidation]; with tool search on, a server connecting mid-session does not [cache-invalidation]. Batch tool-set and settings changes to session start.

M3. TTL economics per MTok. Write costs 1.25x for 5m and 2x for 1h; cache read 0.1x on most models [api-pricing]. Opus 5.5 and Sonnet 5.5 read at 0.05x [api-pricing]; Fable 5.2 and Mythos 5.2 at 0.025x [api-pricing]. The 5m write pays back after one read and the 1h write after two reads [api-pricing]. A lace hook can measure idle gaps between turns and pick 1h only when gaps are frequent enough.

M4. Force a TTL for experiments. `FORCE_PROMPT_CACHING_5M=1` overrides the other TTL controls [cache-ttl]. The precedence order is in prompt-caching.md lines 294-301; this note quotes only the top entry and the 1h entry.

M5. Filter tool output in a PreToolUse hook. The doc's hook matches test commands and returns `updatedInput` with a tail filter appended [hooks]. The same shape works for any command whose full output the model does not need.

M6. Compact at a boundary with focus text. A mid-session `/compact` with a warm cache costs a fraction of the context size [compaction]. Focus text chooses what the summary keeps [cost-usage]. Rewind to an earlier turn instead when abandoning a path; it reuses an already-cached prefix [cache-invalidation].

M7. Set the window in tokens. The env var accepts a token count of `100000` or more and the percentage override is `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` [env-vars] [compaction].

M8. Keep CLAUDE.md short and move workflow text into skills. The doc advises under 200 lines [cost-usage]; skill bodies load on invocation [cost-usage]. The doc's sample context table is illustrative [context-load].

M9. Scoped deny rules do not change the tool list. Only a bare tool-name deny removes a definition; scoped rules are checked at call time and leave the prefix intact [cache-invalidation].

M10. Thinking control. On Opus 4.6 and Sonnet 4.6, `MAX_THINKING_TOKENS` is the fixed budget [env-vars]. On adaptive models use effort levels [cost-usage]. A requested level the model lacks falls back to the highest supported level at or below it [thinking].

## Limits and traps

L1. Switching model, changing effort and toggling fast mode each cost a cold turn on most models. Model switch re-reads the whole history uncached [cache-invalidation]. Effort: each level has its own cache on most models [cache-invalidation]; the 5.5 family and Fable 5.1+ keep the cache on API key or subscription [cache-invalidation]. Fast mode: the first toggle in a conversation reads the whole history uncached [fast-mode].

L2. Idle longer than the TTL means cold. Each cache hit resets the timer [cache-ttl]. The lifetime counts from the start of the request, not its end [api-cache]. The default 1h applies only on a subscription within plan usage [cache-ttl]; past plan usage the main conversation drops to 5m [cache-ttl].

L3. A gateway can silently disable caching. If it strips the markers and still returns success, the whole history bills as uncached input on every turn [cache-invalidation]. A gateway that rejects the marker with a 400 gets the marker moved to the last message instead [cache-invalidation].

L4. Upgrades and resumes rebuild the prefix. A new version typically changes the system prompt or tool definitions [cache-invalidation]. A resumed session keeps the system prompt it started with by default [cache-invalidation].

L5. Old images in the request force reprocessing. Removing old images reprocesses from the earliest removed message [cache-invalidation]. The API limits images and PDFs per request [api-cache].

L6. Hook output is context. Context that hooks add is summarized with the rest of the conversation at compaction [context-load]. It pays tokens every turn until then.

L7. Cache scope is one machine and directory. Parallel sessions in one directory can share it; sequential sessions share only when the startup git snapshot matches [cache-mechanics].

L8. Background activity sends full context. Cross-session messages start a turn with full context when the session is idle [cost-usage]. Goal check-ins allow at most three idle turns per goal [cost-usage]. Prompt suggestions are a short cached request [cost-usage].

L9. The spinner token count is output only. It leaves out what Claude Code sends to the model [cost-usage]; do not read it as input cost.

L10. Subscription limit weighting is NOT IN CONTEXT. The statusline gives `rate_limits.five_hour.used_percentage` and `rate_limits.seven_day.used_percentage` [statusline], present only for Pro, Max and Ultra subscribers [statusline]. Team and Enterprise seats have a rolling five-hour window and a weekly window shared with chat and Cowork [cost-usage]. How a token maps to a percentage is not stated in the pages read.

L11. Haiku 5.5 costs more above 100,000 prompt tokens, counting cache reads and writes [api-pricing] [model-config]. Its 1M window compacts near 400K by default [model-config].

L12. Thinking cannot be turned off on Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable; a saved `alwaysThinkingEnabled: false` has no effect there [settings] [thinking].

L13. Turning auto-compact off also turns idle compaction off [compaction].

L14. Disabling caching raises cost. The DISABLE_PROMPT_CACHING family exists for debugging [cache-ttl].

L15. A cache write nobody reads is pure cost. This is an inference from the multipliers [api-pricing]: a 1h write at 2x with no reads costs more than no cache at all.

## Gaps for the lace

G1. Start-context budget per source. Nothing reports start cost by source. Idea: a SessionStart hook reads `/context` or the statusline `context_window` fields once and writes a per-file table; it flags CLAUDE.md and skill descriptions above a threshold.

G2. Compaction timing. The doc says to compact at natural breaks (prompt-caching.md compaction tip, not quoted) and gives focus text [cost-usage]; no code decides when a break happens. Idea: a Stop hook checks `used_percentage` and the open task list; past a threshold, after a task closes, it prints a `/compact` focus line built from the files still open.

G3. Cache-miss attribution. `/usage` names a likely cause only when it can identify one [cache-stats]. Idea: a statusline command logs `prompt_cache` misses next to the last hook or config change, so the lace can see which of its own changes caused cold turns.

G4. Per-project TTL choice. Idea: compute break-even from measured idle gaps (M3) and write `promptCacheTtl` into project settings. No code does this today.

G5. Tool-set churn. Connecting or disconnecting MCP servers mid-session is a miss when tool search is off [cache-invalidation]. Idea: a SessionStart check that warns when tool search is disabled and the always-loaded tool count is large.

G6. Subagent model routing. `CLAUDE_CODE_SUBAGENT_MODEL` is one fixed default [env-vars]; no code picks a cheaper model per subagent task kind. Idea: a table keyed by task kind (search, log scan, formatting) that sets the model in the spawn call.

G7. Idle-cost switches per profile. `CLAUDE_CODE_GOAL_CHECKIN_MINUTES`, `CLAUDE_CODE_DISABLE_CRON`, `promptSuggestionEnabled` and `crossSessionInbound` can be set per project [env-vars] [settings]. No code picks them from the session's profile.

G8. Output filters for Read and Grep. The docs show a PreToolUse rewrite only for Bash in the pages read. Whether hooks can rewrite other tool output is NOT IN CONTEXT.

## Evidence

### cache-mechanics
Q| <mirror>/cc/prompt-caching.md | Each time you send a message in Claude Code, it makes a new API request.
Q| <mirror>/cc/prompt-caching.md | The match is exact, so a change anywhere in the prefix recomputes everything after it.
Q| <mirror>/cc/prompt-caching.md | In Claude Code, the cache is effectively scoped to one machine and directory
Q| <mirror>/cc/prompt-caching.md | Sequential sessions share the prefix only when the git status snapshot taken at startup matches
Q| <mirror>/cc/prompt-caching.md | two requests share a cache only when their model
Q| <mirror>/cc/prompt-caching.md | Each request that hits the cache resets the timer, so the cache stays warm as long as you keep working

### cache-ttl
Q| <mirror>/cc/prompt-caching.md | Unless you choose a TTL yourself, Claude Code requests the one-hour TTL only on a Claude subscription
Q| <mirror>/cc/prompt-caching.md | Claude Code drops the main conversation to the five-minute TTL, which charges a lower rate for cache writes
Q| <mirror>/cc/prompt-caching.md | If you sign in with an API key or use a cloud provider, set `promptCacheTtl` to `1h` to give the main conversation a one-hour cache
Q| <mirror>/cc/prompt-caching.md | `FORCE_PROMPT_CACHING_5M=1`, which forces five minutes for both buckets
Q| <mirror>/cc/prompt-caching.md | `ENABLE_PROMPT_CACHING_1H=1`, which requests one hour for both buckets
Q| <mirror>/cc/prompt-caching.md | run `claude -p "hello" --output-format json` and read `usage.cache_creation` in the result
Q| <mirror>/cc/prompt-caching.md | set `DISABLE_PROMPT_CACHING` to disable caching for it

### cache-stats
Q| <mirror>/cc/prompt-caching.md | A high read-to-creation ratio means caching is working well
Q| <mirror>/cc/prompt-caching.md | The `Prompt cache (main)` line also names the likely cause of the last miss when Claude Code can identify one
Q| <mirror>/cc/prompt-caching.md | Tokens written to the cache on this turn, billed at the cache write rate

### cache-invalidation
Q| <mirror>/cc/prompt-caching.md | on most models, each effort level has its own cache, so changing effort mid-session recomputes the entire request
Q| <mirror>/cc/prompt-caching.md | means the next request reads the entire conversation history with no cache hits, even though the content is identical
Q| <mirror>/cc/prompt-caching.md | With an API key or a Claude subscription, changing effort keeps the cache on Fable 5.1 and later, Opus 5.5, Sonnet 5.5, and Haiku 5.5
Q| <mirror>/cc/prompt-caching.md | adding a definition invalidates the cache, and so does removing one on purpose
Q| <mirror>/cc/prompt-caching.md | so a server connecting or disconnecting mid-session
Q| <mirror>/cc/prompt-caching.md | When tool search is unavailable or disabled, Claude Code removes the definition from the next request, which invalidates the cache
Q| <mirror>/cc/prompt-caching.md | When you edit a source file Claude already read, the cached prefix stays intact
Q| <mirror>/cc/prompt-caching.md | Claude Code reads these files at session start and holds them in memory
Q| <mirror>/cc/prompt-caching.md | Claude Code checks them when Claude attempts a call, leaving the prefix intact
Q| <mirror>/cc/prompt-caching.md | The remaining history is the same content the cache was built from at that point
Q| <mirror>/cc/prompt-caching.md | A new Claude Code version typically updates the system prompt or tool definitions
Q| <mirror>/cc/prompt-caching.md | By default, the resumed conversation keeps the system prompt it started with
Q| <mirror>/cc/prompt-caching.md | Rejects the marked request with a `400` error naming `cache_control`
Q| <mirror>/cc/prompt-caching.md | your entire conversation history bills as uncached input on every turn
Q| <mirror>/cc/prompt-caching.md | Removing images changes the messages that held them, so the next request reprocesses the conversation from the earliest of those messages onward
Q| <mirror>/cc/prompt-caching.md | The first time you turn fast mode on in a conversation, the next request reads the whole conversation so far uncached
Q| <mirror>/cc/prompt-caching.md | applies them on the next launch, never mid-session
Q| <mirror>/cc/prompt-caching.md | Claude Code also appends system context mid-conversation, such as file-change notices

### api-cache
Q| <mirror>/platform/build-with-claude__prompt-caching.md | By default, the cache has a 5-minute lifetime
Q| <mirror>/platform/build-with-claude__prompt-caching.md | The lifetime is measured from the start of the request that writes or reads the cache entry
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Modifying tool definitions (names, descriptions, parameters) invalidates the entire cache
Q| <mirror>/cc/prompt-caching.md | The API limits how many images and PDFs each request can carry

### api-pricing
Q| <mirror>/platform/about-claude__pricing.md | 5-minute cache write | 1.25x base input price | Cache valid for 5 minutes
Q| <mirror>/platform/about-claude__pricing.md | 1-hour cache write | 2x base input price | Cache valid for 1 hour
Q| <mirror>/platform/about-claude__pricing.md | Cache read (hit) | 0.1x base input price on most models
Q| <mirror>/platform/about-claude__pricing.md | 5-minute duration (1.25x write):** after one cache read
Q| <mirror>/platform/about-claude__pricing.md | 1-hour duration (2x write):** after two cache reads
Q| <mirror>/platform/about-claude__pricing.md | Cache hits and refreshes on Claude Opus 5.5 and Claude Sonnet 5.5 are priced at 0.05x the base input price
Q| <mirror>/platform/about-claude__pricing.md | Cache hits and refreshes on Claude Fable 5.2, Claude Mythos 5.2, Claude Fable 5.1, and Claude Mythos 5.1 are priced at 0.025x the base input price
Q| <mirror>/platform/about-claude__pricing.md | Claude Haiku 5.5 (for prompts up to 100,000 tokens) | $0.10 / MTok | $0.125 / MTok | $0.20 / MTok | $0.01 / MTok | $0.50 / MTok
Q| <mirror>/platform/about-claude__pricing.md | Claude Haiku 5.5 is priced by prompt length: a request whose prompt is over 100,000 tokens pays higher prices
Q| <mirror>/platform/about-claude__pricing.md | The Batch API allows asynchronous processing of large volumes of requests with a 50 percent discount on both input and output tokens

### compaction
Q| <mirror>/cc/prompt-caching.md | A mid-session `/compact` then costs a fraction of what the context size suggests
Q| <mirror>/cc/settings-reference.md | If you turn auto-compact off, [idle compaction](#idlecompaction) turns off too.
Q| <mirror>/cc/settings-reference.md | about an hour has passed since the last request, and your computer stays awake until then
Q| <mirror>/cc/settings-reference.md | which you can [change](#change-the-idle-compaction-threshold) from its default of 200,000
Q| <mirror>/cc/env-vars.md | Set the percentage (1-100) of the auto-compact window at which auto-compaction triggers
Q| <mirror>/cc/env-vars.md | Set the auto-compact window, which is how full the context gets before compaction, to a token count of `100000` or more
Q| <mirror>/cc/model-config.md | an auto-compact window that Anthropic tunes per model for the best cost and performance

### context-load
Q| <mirror>/cc/context-window.md | The counts are illustrative and vary with your CLAUDE.md size, MCP servers, and file lengths
Q| <mirror>/cc/context-window.md | CLAUDE.md, auto memory, MCP tool names, and skill descriptions all load into context
Q| <mirror>/cc/context-window.md | Context that hooks added earlier | Summarized with the rest of the conversation
Q| <mirror>/cc/context-window.md | The subagent uses another 9,890 tokens in its own context window
Q| <mirror>/cc/context-window.md | Re-injected, capped at 5,000 tokens per skill and 25,000 tokens total; oldest dropped first
Q| <mirror>/cc/context-window.md | To see your actual context usage at any point, run `/context` for a live breakdown by category with optimization suggestions
Q| <mirror>/cc/context-window.md | so the file contents stay in its context window, not yours

### cost-usage
Q| <mirror>/cc/costs.md | It covers the main conversation only, not subagents
Q| <mirror>/cc/costs.md | it tells you how much of your usage the row applies to, not how much the change saves
Q| <mirror>/cc/costs.md | draws from a per-seat allowance that resets on a rolling five-hour window and a weekly window
Q| <mirror>/cc/costs.md | Its breakdown recommends a change for behaviors behind 10% or more of your recent usage
Q| <mirror>/cc/costs.md | Claude Code sends your full conversation with every request, and each time Claude uses tools it sends another request
Q| <mirror>/cc/costs.md | Aim to keep CLAUDE.md under 200 lines by including only essentials
Q| <mirror>/cc/costs.md | Claude Code starts at most three idle check-ins per goal between your prompts
Q| <mirror>/cc/costs.md | as a new turn when this session sits idle, sending your full context each time
Q| <mirror>/cc/costs.md | tells Claude what to preserve during summarization
Q| <mirror>/cc/costs.md | **What it leaves out**: what Claude Code sends to the model
Q| <mirror>/cc/costs.md | so it is mostly cache reads plus a few output tokens

### hooks
Q| <mirror>/cc/costs.md | # If running tests, keep only the last 100 lines
Q| <mirror>/cc/costs.md | updatedInput: (.tool_input + {command: $filtered})

### thinking
Q| <mirror>/cc/model-config.md | If you set a level the active model does not support, Claude Code falls back to the highest supported level at or below the one you set
Q| <mirror>/cc/model-config.md | A level you pick in the session, such as with `/effort`, the `/model` picker
Q| <mirror>/cc/model-config.md | Fable models, Sonnet 5 and later, Haiku 5.5, and Opus 4.7 and later always use adaptive reasoning
Q| <mirror>/cc/model-config.md | On these models, the model decides per step how much to think based on the effort level
Q| <mirror>/cc/settings-reference.md | Thinking is on by default, so `true` changes nothing
Q| <mirror>/cc/settings-reference.md | On models that always think, such as Opus 5.5, Sonnet 5.5, Haiku 5.5, and the Fable models
Q| <mirror>/cc/settings-reference.md | Lower levels are faster and cheaper on straightforward tasks, and higher levels reason more deeply on complex problems
Q| <mirror>/cc/costs.md | Thinking tokens are billed as output tokens, and the default budget can be tens of thousands of tokens per request
Q| <mirror>/cc/costs.md | Adaptive-reasoning models ignore nonzero budgets, so use effort levels there instead
Q| <mirror>/cc/env-vars.md | Set to `1` to omit the `thinking` parameter from the API requests
Q| <mirror>/cc/env-vars.md | fall back to the fixed thinking budget controlled by `MAX_THINKING_TOKENS`

### model-config
Q| <mirror>/cc/model-config.md | A Haiku 5.5 request costs more per token when its prompt is longer than 100K tokens
Q| <mirror>/cc/model-config.md | On [current models with a native 1M context window](#default-auto-compact-thresholds), `auto` is 400K
Q| <mirror>/cc/model-config.md | Claude Code automatically uses [prompt caching](https://code.claude.com/docs/en/prompt-caching.md) to optimize performance and reduce costs

### settings
Q| <mirror>/cc/settings-reference.md | The one-hour lifetime keeps the cache warm across longer breaks
Q| <mirror>/cc/settings-reference.md | the Anthropic API redacts thinking blocks and Claude Code shows a collapsed stub

### env-vars
Q| <mirror>/cc/env-vars.md | Override the default token limit for [file reads](https://code.claude.com/docs/en/tools-reference.md#large-files), which is 25,000 tokens
Q| <mirror>/cc/env-vars.md | Maximum number of tokens allowed in MCP tool responses (default: 25000)
Q| <mirror>/cc/env-vars.md | Set to `1` to disable [session-scoped scheduled tasks]
Q| <mirror>/cc/env-vars.md | Set to `1` to run with a minimal system prompt and the Bash, file read, and file edit tools
Q| <mirror>/cc/env-vars.md | How many minutes background work can keep an active goal waiting before Claude Code
Q| <mirror>/cc/env-vars.md | Set to `1` to force one model onto subagents, teammates, and workflow agents
Q| <mirror>/cc/env-vars.md | Set to `1` to remove built-in commit and PR workflow instructions and the git status snapshot
Q| <mirror>/cc/env-vars.md | Set `5m` or `1h`, the only values Claude Code accepts, to choose the
Q| <mirror>/cc/env-vars.md | The default model for [subagents](https://code.claude.com/docs/en/sub-agents.md#choose-a-model), [agent team](https://code.claude.com/docs/en/agent-teams.md#specify-teammates-and-models)
Q| <mirror>/cc/env-vars.md | Unset or `true` defers MCP tools, except in the

### monitoring
Q| <mirror>/cc/monitoring-usage.md | Input token count from the API usage block. Excludes tokens read from or written to the prompt cache
Q| <mirror>/cc/monitoring-usage.md | `cache_read_tokens`: Number of tokens read from cache
Q| <mirror>/cc/monitoring-usage.md | the number of tokens the API response reports as written to the cache with a five-minute

### statusline
Q| <mirror>/cc/statusline.md | Token counts currently in the context window, from the most recent API response
Q| <mirror>/cc/statusline.md | Whether the total token count (input, cache, and output tokens combined) from the most recent API response exceeds 200k
Q| <mirror>/cc/statusline.md | Percentage of the 5-hour or 7-day rate limit consumed, from 0 to 100
Q| <mirror>/cc/statusline.md | appears only for claude.ai Pro, Max, and Ultra subscribers
Q| <mirror>/cc/statusline.md | `total_input_tokens` is the sum of `input_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens`

### tool-search
Q| <mirror>/cc/tool-search.md | Tool definitions can consume large portions of the context window (50 tools can use 10-20K tokens)
Q| <mirror>/cc/tool-search.md | Tool search is off, and tool definitions load upfront, until the definitions it can defer reach 10%

### fast-mode
Q| <mirror>/cc/fast-mode.md | The first time you enable fast mode in a conversation, you pay the full fast mode uncached input token price

### classifier
Q| <mirror>/cc/auto-mode-classifier-billing.md | to no longer charge for classifier requests in Claude Code
Q| <mirror>/cc/auto-mode-classifier-billing.md | by setting `CLAUDE_CODE_AUTO_MODE_SERVER` to `0` before you start the session

### code-review
Q| <mirror>/cc/code-review-costs.md | Code Review is billed on token usage through [usage credits](https://support.claude.com/en/articles/12429409-extra-usage-for-paid-claude-plans), separately from your plan

### plugins
Q| <mirror>/cc/measure.md | Every session where a plugin is enabled includes the names and descriptions of its skills, agents, and commands
Q| <mirror>/cc/measure.md | Token counts are estimates and may differ from actual usage.

