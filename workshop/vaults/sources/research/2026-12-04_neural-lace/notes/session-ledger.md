# Session ledger: where claude-usage went on this PC

Reader: session-ledger. Snapshot: 2026-12-04T04:18:05Z (`<scratch>/ground/snapshot.txt`).
The transcripts are live (a workflow was still running), so every count below moves by a few percent between runs. The
numbers come from one run of the tools in the same command, so they agree with each other.

Tools written (the only files I wrote besides this note):
- `<scratch>/tools/ledger.py` (per transcript and total; dedupes on message.id)
- `<scratch>/tools/ledger_delta.py` (tokens that tool results added to the context, from prompt growth)
- outputs: `<scratch>/ground/ledger-output.txt`, `<scratch>/ground/ledger-delta-output.txt`

Scope: 23 transcript files under `/root/.claude/projects`. One main session `40f02955-bc2a-5c99-9302-abad1ad4bf78.jsonl`;
22 subagent files under `subagents/workflows/wf_*/agent-*.jsonl`. Five of the 22 are `journal.jsonl` with no usage lines; 17 are agents that made model requests.

## What exists

| name | model work it replaces or avoids | Claude Code event or command it runs on | mechanism (one line) | measured effect and source | evidence |
|---|---|---|---|---|---|
| trim.pointer | the model reading a long shell output in full | PostToolUse, Bash and PowerShell | output over LIMIT=6000 bytes goes to `scratch/out/<tool_use_id>.txt`; the session gets a header and KEEP=4000 bytes, half from each end, via `updatedToolOutput` | bench probe: 33,500 bytes of long output become 4,702 bytes on the "stack savers" row (STACKS.md:33; column defined STACKS.md:7). Effect on real traffic: not measured. The main session transcript has 0 lines with `scratch/out`, so this hook did not act in session 40f02955 | `<repo>/loadout/kits/shrink/trim/trim.pointer/trim_pointer.py:32`; docstring lines 1-13; `<repo>/workshop/maps/PIECES.md:184` |
| trim.same | the model reading output identical to an earlier one | not checked (a shell command, per PIECES.md:187) | a repeat of the same output becomes one line | measured here by repeatsGHM (below): 1 whole repeat in 375 Bash results of 400+ bytes; 3.3% of Bash line bytes were lines already seen | `<repo>/workshop/maps/PIECES.md:187`; repeatsGHM run output (this session) |
| reads.once | re-reading an unchanged file in one context | not checked (PIECES.md says only "a file read again, unchanged, in the same context") | a repeat read becomes one line | this session's 16 Read calls hit 9 distinct files, 5 of them read more than once (3, 3, 2, 2, 2). Saving: at most a few calls, not measured | `<repo>/workshop/maps/PIECES.md:62`; ledger output "files Read more than once" |
| trim.diff, trim.echo | file-edit and shell results echoed in full | PostToolUse (trim_diff.py:74 names `hookEventName` PostToolUse) | return `updatedToolOutput` with a shorter file or stdout | not measured | `<repo>/loadout/kits/shrink/trim/trim.diff/trim_diff.py:74`; `<repo>/loadout/kits/shrink/trim/trim.echo/trim_echo.py:81` |
| cache.keep | a mid-session /model switch that empties a warm prompt cache | /model | asks, with the cost, before the switch | not measured here. The usageGHM "cold" column for this session is 0 | `<repo>/workshop/maps/PIECES.md:94`; usageGHM output |
| usageGHM | the user's own estimate of what a workspace's sessions cost | on command only (no hook) | one row per session from transcripts: calls, write, read, out, cold resumes, hook KB, tool-result KB, helper count | ran on `/home/user`: 42 calls, 220k write, 6.3M read, 54k out at the 04:01 snapshot; the ledger gave 42 / 220,306 / 6,313,803 / 53,563 for the same file. Tool-result KB: 175 vs 174,945 bytes. Helpers: 0 (wrong, see Limits) | `<repo>/loadout/usageGHM.py:161` (helper glob), `:100-106` (per-message dedupe), `:145` (main-only result count) |
| benchGHM --hindsight | a hook's real saving, judged before it is built | on command | replays each saver's reply() on the recorded tool calls; counts bytes kept out of context and "carried" bytes (times later API calls) | not run here. Its docstring says no session runs and no token is spent | `<repo>/workshop/bench/benchGHM.py:2393` (HINDSIGHT dict), `:2405` (hindsight), docstring line 2412 ("carried") |
| benchGHM start_bytes | static bytes every session starts with | on command | sums SessionStart hook output, skill name/description lines, rules with no `paths:`, CLAUDE.md; excludes tool definitions and system prompt | not re-run. Docstring quotes `--startload` at 32,998 start tokens against 16,027 with the tool list cut | `<repo>/workshop/bench/benchGHM.py:1809`, docstring `:1813` |
| benchGHM ttl | whether a 5-minute or 1-hour cache is cheaper | on command | prices cache gaps on transcripts (write 1.25x vs 2x, read 0.1x) | not measured here | `<repo>/workshop/bench/benchGHM.py:2357` |
| benchGHM calls_made | which tools, skills, MCP servers and agents were used | on command | counts tool_use blocks by name over transcripts | overlaps the ledger's tool count; no tokens | `<repo>/workshop/bench/benchGHM.py:2310` |
| benchGHM helper_transcripts | cost of helper sessions started from a shell | on command | takes top-level `*.jsonl` in the repo's project folder | misses workflow subagents (they sit one folder deeper) | `<repo>/workshop/bench/benchGHM.py:1105` |
| repeatsGHM | repeated tool output (the trim.same kill test) | on command | per tool: whole repeats of 400+ byte results, and line bytes already seen | run here (table below) | `<repo>/workshop/bench/repeatsGHM.py:1-12` |
| atlasGHM | nothing (page builder) | on command | reads PIECES.md, presets, usage.txt rows; writes ATLAS.html | no transcript reading: nothing overlaps this ledger | `<repo>/workshop/bench/atlasGHM.py:1-12`, `:104` |
| Claude Code native: persisted tool results | a very long tool result sitting whole in context | any tool result | writes the full output to `projects/<p>/<session>/tool-results/<id>.txt` and puts a 2 KB preview and the path in the transcript | 37 persisted results across the transcripts; 7 in the main session, sizes 12.5 to 26.2 KB. The threshold itself is NOT IN CONTEXT. Not a GithubMaster piece: no `.py` file in the repo contains the text | `/root/.claude/projects/-home-user/40f02955-bc2a-5c99-9302-abad1ad4bf78.jsonl:33` ("Output too large (13KB). Full output saved to: ...") |
| Claude Code native: updatedToolOutput | replacing what the model sees of a tool result | PostToolUse | a hook returns `updatedToolOutput` and the model sees that instead | documented (quote in the Q lines below); trim.pointer uses it; not measured here | `<mirror>/cc/hooks.md:1239` |
| Claude Code native: SubagentStart context | focus or rules for a subagent at spawn | SubagentStart | `hookSpecificOutput.additionalContext` adds context; no blocking | documented (Q lines below); not measured | `<mirror>/cc/hooks.md:1232` |
| Claude Code native: agent prefix record | nothing: a record of what the start prompt held | written per subagent, next to its transcript | `agent-<id>.prefix.json`: tool names (64), system fold parts with lengths, `thinkingDisplay`, `effortValue`, `is1hCacheTTL` | one agent: system fold of 36,866 characters in 5 parts; user reminder blocks 12,888 characters; `thinkingDisplay: omitted`; `effortValue: medium`; `is1hCacheTTL: false` | `/root/.claude/projects/-home-user/40f02955-bc2a-5c99-9302-abad1ad4bf78/subagents/workflows/wf_f1080301-8d7/agent-afea6af5557d343e9.prefix.json` (state and outlines keys) |

## Measured numbers (snapshot 2026-12-04T04:18:05Z)

All-transcript totals (`ledger-output.txt`, TOTAL block):
- Requests: 374 (main 45; subagents 329). Average per file over the 23 files: 16.26.
- Tokens processed (prompt + output): 46,625,223. Prompt = 45,950,071; output = 675,152.
- Shares of all tokens processed: cache reads 94.2% (43,904,242); cache writes 4.4% (2,045,082); fresh input 0.0% (747); model output 1.4%.
- Thinking share of output: 56.7% (383,025 thinking tokens). Caveat: the thinking text is empty in the transcript (see Limits).
- Main session alone: 45 requests, start context 84,476 tokens, 7,278,392 processed (15.6% of total).

Start context (the part every request re-reads):
- Main session first request: 84,476 tokens.
- Subagent first request (n = 17): min 67,676; median 67,925; max 91,880; mean 70,596.
- Start context re-read = sum over requests of the first prompt size: 26,346,440 tokens = 57.3% of prompt tokens (56.5% of all processed). Computed per file, so it is an upper bound: it assumes every later request carries the whole start.

Tool output (`ledger_delta.py`, estimate from prompt growth: growth between request k and k+1 minus output k, split across the tool results between them by bytes):
- Tokens that tool results and user turns added to context: 796,480 in total (main 92,584). Bash 674,447; Read 84,567; Grep 20,947; no tool result 12,183; Workflow 2,959; StructuredOutput 812; Write 357; Edit 208.
- Carried (added tokens x later requests): 14,769,709 = 32.1% of prompt tokens, 31.7% of all processed. Bash 12,481,591 (84.5% of the carried tool tokens); Read 1,563,720; Grep 460,715; Workflow 51,895.
- Residual of prompt tokens not explained by start context or carried tool growth: about 4.8M (10.5%). That is model output carried back in context plus estimation error. Not separated.
- Raw tool-result bytes (ledger TOTAL): Bash 1,528,613; Read 231,702; Grep 44,995; Workflow 6,525; StructuredOutput 2,488; Write 816; Edit 354. Bash is 84% of bytes.

Requests and subagents (computed with the ledger functions, 17 agents with requests):
- Requests per agent: mean 19, median 21, range 3 to 48.
- Tool calls per agent: mean 25, median 28.
- Processed per agent: mean 2,314,519; median 2,330,192.
- Start context x requests per agent: median 1,428,861; mean 1,326,178 (57% of the mean processed).
- Subagents = 84.4% of all tokens processed.

Repeats (`repeatsGHM.py`, run here):

| tool | results of 400+ bytes | whole repeats | line bytes | line bytes seen before | share |
|---|---|---|---|---|---|
| Bash | 375 | 1 | 1,457,134 | 48,702 | 3.3% |
| Read | 28 | 0 | 257,830 | 5,113 | 2.0% |
| Grep | 17 | 0 | 60,697 | 1,216 | 2.0% |

Bash commands repeated: 1 pair out of 354 calls (a `mkdir` in the live session). The 10 largest tool results in ledger-output.txt ran from 11.9 to 17.3 KB; most were Read of GithubMaster recipe and cache docs, plus Bash and Grep output of workflow agents.

## Answers to the lead's questions (same snapshot)

- Start context re-read on every request: 57.3% of prompt tokens, 56.5% of all tokens processed (26.3M of 46.6M).
- Tool output: 31.7% of all tokens processed as carried re-reads (estimate, 14.8M); Bash is 84% of that. Raw tool-result bytes: 1.82 MB, Bash 84%.
- Model output: 1.4% of all tokens processed (675,152). Thinking is 56.7% of output, but its text is empty in the transcript.
- Average requests per agent: 19 (median 21, range 3 to 48) over 17 agents; the main session made 45.
- One subagent start here: about 68,000 start tokens (median 67,925): written to cache once, then re-read by each of its requests. The median agent re-reads 1.43M start tokens over 21 requests, which is about 61% of its 2.33M processed.
- Single change that would remove the most tokens, by these numbers: cut what every request re-reads, the start context. Halving it would remove about 13.2M tokens, 28% of all processed, if the halving held on every request. The next candidate, Bash output, is 12.5M carried tokens (27%), and no cut removes all of it. Neither cut is measured on these transcripts, and the start cut has no measured route yet (the 64 tool definitions are unsized in the record).

## Mechanisms worth copying

1. Dedupe model calls on `message.id`, and take usage from the line with the largest `output_tokens`. A reply streamed over several lines repeats its usage with growing output. Code: `<scratch>/tools/ledger.py` (`analyse`, the `usage_by_id` block). usageGHM keeps the last line instead (`<repo>/loadout/usageGHM.py:100-106`); both agreed on the main session in this run.

2. Measure what a tool result costs as the prompt grows, not as bytes. For consecutive distinct requests k and k+1: `growth_k = prompt(k+1) - prompt(k) - output(k)`. Share growth_k across the tool results between them by bytes. This needs no bytes-to-tokens ratio, which this run did not measure. Code: `<scratch>/tools/ledger_delta.py`. Its carried figure (x later requests) is the number that matters, because each later request re-reads the result from cache.

3. "Carried" bytes as the unit for judging a saver, which benchGHM already uses in its hindsight docstring: a saved byte is multiplied by the calls that follow it in the same context (`<repo>/workshop/bench/benchGHM.py:2412`).

4. Cache price arithmetic from the docs (cited in the Q lines below): a 5-minute cache write costs 1.25x base input, a 1-hour write 2x, a read 0.1x. A cache read costs one tenth of a fresh input, so the 94% read share is cheap per token but large in count.

5. Subagent accounting: each workflow has `subagents/workflows/<wf_id>/` with `agent-<id>.jsonl` (transcript), `agent-<id>.meta.json` (agentType, description, workflowPhase, model, `spawnDepth`), `agent-<id>.prefix.json` (outline and lengths of the start prompt, tool names, `effortValue`, `thinkingDisplay`), and `journal.jsonl` (`launched`, `started`, `result` events with the agent's label and phase). A lace that reports per-agent cost should read these, not only the transcript.

6. Native persistence already trims large results: results of 12.5 KB and up (observed) are saved whole to `tool-results/<id>.txt` and the transcript keeps a 2 KB preview with the path (`/root/.claude/projects/-home-user/40f02955-bc2a-5c99-9302-abad1ad4bf78.jsonl:33`). A lace hook should decide on purpose whether it runs before or after this, or the two will double-count.

7. Repeat detection that is cheap: byte-identical repeats of results 400+ bytes (repeatsGHM) and line-level repeats of 20+ characters. Both are offline; no model runs.

## Limits and traps

- Live data. Between runs minutes apart the file count went from 20 to 23 and total requests from 250 to 374. Always write the snapshot time next to any number.
- Hidden helpers. usageGHM (`<repo>/loadout/usageGHM.py:161`) and benchGHM helper_transcripts (`<repo>/workshop/bench/benchGHM.py:1105`) look only one folder deep. For the main session they report `helpers 0 (0)` while 22 subagent files exist under `subagents/workflows/`. Every workflow agent is invisible to both.
- Thinking is billed but not visible. Thinking blocks have `"thinking":""` plus a signature, and the prefix record says `thinkingDisplay: omitted` (`agent-afea6af5557d343e9.jsonl:33`). Thinking tokens can be counted from `output_tokens_details.thinking_tokens` but not audited. The 57% share is a fact about billing, not about what the model reasoned.
- Byte repeats are rare here. Only 1 of 375 Bash results repeated exactly; 3.3% of Bash line bytes were already seen. A trim.same-style pointer has little to hit on this traffic.
- The bench's own start figure is not this figure. benchGHM says `--startload` read 32,998 start tokens (16,027 with tools cut). Our subagents start at about 68,000 tokens. The gap is not explained here: different setup, and the bench number is from a workspace start, not a workflow agent. NOT IN CONTEXT: the tokens of the tool definitions in these subagents. `prefix.json` has 64 tool names and per-tool hashes but no tool sizes.
- Start-context composition is only partly visible. One agent's prefix record shows a 36,866-character system fold and four user-side text blocks totalling 12,888 characters. Characters are not tokens, and the 64 tool definitions are not sized anywhere in the record.
- Carried-token figures are estimates. ledger_delta attributes prompt growth by bytes; the residual (about 10%) is not split. Treat tool shares as ±5 points.
- Bash dominates the carried tool output (84%). trim.pointer (6,000-byte LIMIT) is the kit piece aimed at that; it did not act in this session, and its effect on this traffic is not measured.
- Hook output is capped: "A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters" (Q line below). A lace hook cannot inject more than that per event.
- Not checked: compaction events in these transcripts (`compact_boundary`), whether PostToolUse input carries usage, and the per-request cost of a hook's own output. Not measured; NOT IN CONTEXT.
- Cache write and read pricing is from the docs and was not checked against billing.

## Gaps for the lace

1. Start context re-read (57% of prompt tokens). No code shrinks a subagent's tool list or system fold per role. Idea: at spawn, pass only the tools that the role used in its last N transcripts (counts from `calls_made`), then compare `toolNames` length in `prefix.json` before and after.
2. Bash output carried (84% of carried tool tokens). trim.pointer exists and is unmeasured on this traffic. Idea: replay trim.pointer with the hindsight method on these 23 files, with several LIMIT values below the observed 12.5 KB persistence, before installing anything. The replay needs no tokens.
3. Requests per agent (mean 19). Each request re-reads the whole start. No code batches a subagent's work to cut its request count. Idea: a count-per-role table from the ledger and a warning when a role passes its median.
4. Thinking (57% of output, unseen). No code sets or reports an effort level per role from measured thinking tokens. `effortValue` is already in the prefix record. Idea: a per-role effort default chosen from `thinking_tokens` per agent, checked by the ledger.
5. Hidden helper accounting. The two existing tools miss workflow subagents. Fix: recurse under `subagents/` (rglob) in usageGHM and helper_transcripts; this is a one-line change each, not made here.
6. Live per-tool ledger. Nothing writes tokens per tool as the session runs. The ledger is offline and estimates from prompt growth. Idea: a Stop-hook step that runs ledger_delta on the current transcript and appends one row per session.
7. Repeated reads of the same file (5 of 9 files, 16 calls). reads.once exists but its event is unchecked. Small volume; low priority.
8. Native-threshold overlap. The 12 KB persistence and trim.pointer's 6 KB LIMIT both act on long Bash output. Nothing decides which one wins. Idea: one piece that owns the decision and records its choice in the ledger.

## Quotes from the docs mirror (machine-checked)

Q| <mirror>/cc/hooks.md | `updatedToolOutput` replaces the tool's result
Q| <mirror>/cc/hooks.md | A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters
Q| <mirror>/cc/hooks.md | `hookSpecificOutput.additionalContext` adds context for Claude.
Q| <mirror>/cc/hooks.md | Runs when Claude spawns a subagent with the Agent tool
Q| <mirror>/cc/hooks.md | Per-type token breakdown of the final API request
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Cache write tokens with a 5-minute TTL are 1.25 times the base input tokens price.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Cache write tokens with a 1-hour TTL are 2 times the base input tokens price.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | All other models use the standard 0.1x multiplier.
Q| <mirror>/platform/build-with-claude__prompt-caching.md | Ensure a cache hit when a growing conversation pushes your breakpoint 20 or more blocks past the last cache write
