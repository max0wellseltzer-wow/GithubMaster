type: research
status: closed
blocked-by: 08

## Question

Where does a long session's usage go, by the newest published measurements and ours, and which of it can code
take over without losing quality?

## Resolution

2026-11-23. Sources (their numbers, not ours):
- arXiv 2607.12161, "Token Reduction Is Not Cost Reduction" (Claude Code 2.1.201, 2,848 provider-billed runs):
  the harness's own prefix (system prompt and tool definitions) was 74.7% of cost and 92% of cache reads; tool
  outputs 3.3%. Cutting tool output 38.4% raised billed cost 6.8%: later first edit, more re-retrieval, and "each
  added turn re-transmits the cached prefix". Keep dense evidence (tracebacks, test output, exact bytes).
- arXiv 2601.16746, SWE-Pruner: reads were 76.1% of tokens (Sonnet 4.5, SWE-bench Verified); line pruning given
  the agent's own goal per read cut tokens 23.1% and cost 26.8%, solve rate 70.6 -> 72.0%.
- arXiv 2508.21433, The Complexity Trap: masking old observations was 52% cheaper than the raw agent, and as good
  as LLM summarisation. arXiv 2510.00615, ACON: peak tokens -26 to -54%.
- Anthropic context editing (clear_tool_uses): clears old tool results past a threshold; invalidates the cache
  prefix where it clears. Reachable from Claude Code itself: `CLAUDE_CODE_EXTRA_BODY` from the shell
  environment or a `--settings` file puts the edit in the request, and it replaces the CLI's own edits list
  (seen live 2026-11-24, CLI 2.1.331, haiku, one run: 8,541 tokens cleared, cache read -14.6%, 3 of 6 codes
  recalled against 6 of 6; probe note r18). With a warm cache it costs more than a compaction per token freed
  (arithmetic, r18 part D); a lead for the cold return only.

Measured here, haiku, one turn, 2026-11-23 (`benchGHM.py --startload` does this from now on):
- GithubMaster as this PC starts it: 22,179 tokens. Skills and commands 4,714 of it, hooks 1,724, per-machine
  sections 1,234, MCP 894. Without Max's user settings: 44,416 tokens and 82 tools; his user deny list and
  ENABLE_TOOL_SEARCH already halve it, but only on this PC and not in the bench, whose arms leave user settings out.
- A bare repo started from the desktop app: 32,998 tokens and 30 tools; with tools.lean 16,027 and 15 tools.
  Denying ToolSearch too loads every deferred schema whole: 58,533.
- The 98 skills listed come from plugins Max uses (mattpocock-skills 27, caveman 22, superpowers 15) and 28
  user and built-in skills. Switching off the 17 plugins he rarely calls saved 117 tokens (only one was loading),
  so no piece was kept for it. A project's skillListingBudgetFraction changed nothing.
- Cache writes in these runs are the one-hour kind (`ephemeral_1h`), billed at twice the input price, not 1.25x.
- The result event's `usage` can hold only what followed the last compaction; `modelUsage` is the whole run. The
  bench reads `modelUsage` from 2026-11-23; earlier rows' token counts may be short, their cost is whole.

Built from this: tools.lean (the prefix), reads.once (repeat reads; cut 2026-11-23, no receipt, ticket 06), trim.pointer's pytest cut (failures kept
whole, passing noise dropped), packet.state (resume by code), the `lean-long` preset, and the bench's
`--startload`, `--rent` and `<preset>~<piece>` arms. What each buys is measured by the arms, not claimed here.

## Five runs an arm, long task, sonnet, 2026-11-23 (all right; list $ from the billed total)

| arm | runs | median $ | range $ | median cache write | median turns | median wall s |
|---|---|---|---|---|---|---|
| bare | 5 | 0.399 | 0.36-0.63 | 55,620 | 15 | 539 |
| lean-long | 5 | 0.213 | 0.16-0.54 | 32,405 | 10 | 326 |
| lean-long without tools.lean | 5 | 0.365 | 0.21-0.54 | 45,130 | 16 | 494 |
| lean-long without reads.once | 5 | 0.182 | 0.18-0.23 | 28,769 | 2 | 324 |
| lean-long without trim.pointer | 5 | 0.208 | 0.18-0.32 | 30,866 | 11 | 346 |

- After the fractal.base fix (ef7b34b) every lean-long run ($0.16-0.26, 4 runs) cost less than every bare run
  ($0.36-0.47, 4 runs): about half, and faster. The one dear lean-long run ($0.54) came before the fix.
- tools.lean carries most of it: without it the median rises to $0.365, near bare. Ranges still overlap.
- reads.once and trim.pointer show nothing on this task, and it gives them nothing to do: lean-long sessions read
  about two files and re-read one file in five runs. They are kept for a task that reads a lot; this one cannot
  judge them. A heavy-reading task is the next sheet to write.
- From now on each row carries `pieces_sha` (the code of the preset's pieces) and --rent compares only rows of the
  same code; these rows are "before pieces_sha".

## Loaded and never called (`benchGHM.py --unused C:/GithubMaster`, 1,680 transcripts, 2026-11-23)

- MCP servers: 8 of 8 never called: graphify and context7 (their 12 tools load in every session; graphify is used
  through its command line instead), and the six claude.ai connectors (Asana, Atlassian, Carta, HubSpot, Notion,
  Vercel). The MCP part of the start was 894 tokens (haiku), so this is a small cut, but a free one.
- Skills: 61 of 98 listed never called through the Skill tool, among them 17 of caveman's and 17 of mattpocock's.
- Agents: 3 of 12 never started.
These are candidates for Max, not cuts: a skill called once a year may still earn its listing.

## The read task, and what real sessions read (2026-11-23)

Read task (`read-task/`), sonnet, one run each, all right: bare $0.357, lean-long $0.354, lean-deep $0.314. The
sessions read through Bash (grep, sed -n) and called Read 1 to 5 times, so the read savers again had little to do.

The last 300 transcripts on this PC (Max's own sessions), counted by script:
- Read is the reading tool: 3,581 Read calls against 280 shell file reads (cat, sed -n, head, tail).
- Read results: 2,236, 16.1 MB. Unchanged repeats (same file, range and bytes, no compaction between): 197, 7.0%
  of the bytes, what reads.once removes. Whole reads over 400 lines: 76, 17.7% of the bytes, what reads.outline
  turns into an outline and a ranged read.
- Shell results: 5,623, 11.0 MB. The same command with the same output again in a session: 2.7% of the bytes. Too
  little to build for; no piece made.
So the bench's tasks under-read compared with real work: they cannot judge the read savers, and real sessions say
those are about a quarter of what Read brings in. A task that reads like Max's sessions is still to be written.

## The prompt cache's lifetime (2026-11-23)

Claude Code reads `CLAUDE_CODE_PROMPT_CACHE_TTL` ("5m" or "1h"); its own help text, read from the binary: automatic
is "1 hour on a Claude subscription", and "1-hour cache writes are billed at a higher rate" (2x the input price
against 1.25x). Subagents and helper requests have their own, `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`, automatic 5m.
`benchGHM.py --ttl 400` on Max's newest 400 transcripts (8,688 calls): median gap 41 s, 9.1% of calls after a gap
over 5 minutes, and those would rewrite the whole context under a 5-minute cache. Result: a 5-minute cache would
cost 1.261x the 1-hour one. For Max's interactive sessions the 1-hour default is right. For runs with no person in
them (bench, headless, long autonomous work) gaps are short: `long-task/long-exam-5m.toml` measures that.

Measured, long task with `CLAUDE_CODE_PROMPT_CACHE_TTL=5m` (`long-exam-5m.toml`), sonnet, 3 runs an arm, all right,
no 1-hour writes in any: bare median $0.336 ($0.25-0.36) against $0.399 at the default; lean-long median $0.160
($0.15-0.20) against $0.213. With no person in the run, a 5-minute cache is cheaper. Applied where GithubMaster
starts sessions itself for one or a few quick calls (judge_check, the bench's replays); the exam keeps what the sheet
says, so the default stays measured.

## Resume after /clear, five runs an arm (task 4, sonnet, 1-hour cache, 2026-11-23; all right)

| arm | session 1 + 2, median $ | range $ | session 2 alone, median $ | range $ |
|---|---|---|---|---|
| bare | 0.568 | 0.33-0.85 | 0.170 | 0.13-0.24 |
| lean-long | 0.366 | 0.30-0.42 | 0.149 | 0.14-0.16 |
| lean-long without packet.state | 0.383 | 0.36-0.54 | 0.169 | 0.16-0.35 |

lean-long is 36% cheaper than bare over both sessions. With the packet, session 2 (the one that re-orients) cost
$0.14-0.16 in five runs out of five; without it $0.16-0.35, one run reaching 21 turns. The ranges touch at $0.16, so
it is not yet a receipt by the rent rule, but every run with the packet cost no more than the cheapest run without.
