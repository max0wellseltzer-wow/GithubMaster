type: research
status: open
blocked-by: 15

## Question

Fifty usage savers for long, context-heavy Claude Code work, each drawn from current research, each one a thing a
session can switch on again, and each one costed before it is kept.

## The catalog (2026-11-23; rows 3, 5, 6, 12, 13, 14, 15, 21, 22 corrected 2026-11-28 against the code and ticket 10)

Status: BUILT = in loadout with a selftest (`lean-deep` = lean-long plus the read and memory savers under test); HAS = exists on this PC, not in loadout; IDEA = not built.
No row is MEASURED yet: a saving counts only when `benchGHM.py --rent` says RECEIPT (every run without it dearer
than every run with it). Lever = which part of the bill it moves (prefix, reads, tool output, turns, cache,
memory, output). Sources by number at the end; their numbers are their own.

| # | saver | lever | how it switches on | status | source |
|---|---|---|---|---|---|
| 1 | Unused built-in tools denied: their schemas leave every request | prefix | `tools.lean` | BUILT; probe 32,998 -> 16,027 start tokens | 1 |
| 2 | ToolSearch never denied: deferred schemas stay deferred | prefix | `tools.lean` keeps it; `ENABLE_TOOL_SEARCH` | BUILT; denying it: 58,533 | probe |
| 3 | Skill descriptions name-only; the librarian finds the body on disk | prefix | `listing.py apply` (skill-maestro); since 2.1.331 also the settings key `skillOverrides` (on / name-only / user-invocable-only / off; not for plugin skills) | HAS; the key read in the binary 2026-11-24, not used by any piece | 2 |
| 4 | Unused claude.ai connectors denied per repo (6 loaded at start, 0 calls in 1,660 transcripts) | prefix | `deniedMcpServers` in a piece | IDEA | probe |
| 5 | Per-machine sections moved out of the system prompt for headless runs (-1,234 tokens) | prefix | `--exclude-dynamic-system-prompt-sections` in bench and scripts | IDEA (only a `--startload` probe label, benchGHM.py; not on the bench's own calls: read 2026-11-24) | probe |
| 6 | Start-load gate: a commit that grows a preset's start prefix past its budget fails | prefix | `benchGHM.py --startload` in config/checks.txt | IDEA (measure built; not in config/checks.txt, which only Max edits: read 2026-11-24) | 1 |
| 7 | Max's rulings injected only when the files they govern are touched, as fractal.rules does for cards | prefix | a rules piece on PreToolUse | IDEA | 2, 9 |
| 8 | SessionStart hook text kept byte-stable (no counters, times) so the prefix after it caches across sessions | cache | audit of every SessionStart piece | IDEA | 3, 4 |
| 9 | No model or effort switch mid-task: each model has its own cache | cache | `cache.keep` | BUILT | 3, 4 |
| 10 | No edit of a file loaded at start (CLAUDE.md, rules) mid-task: it rewrites the cached prefix | cache | a PreToolUse warning | IDEA | 3 |
| 11 | Cache TTL fitted to the real gaps between requests (writes here are 1-hour, 2x input price) | cache | `CLAUDE_CODE_PROMPT_CACHE_TTL`; `benchGHM.py --ttl N` decides | BUILT: 1h is 26% cheaper for Max's interactive sessions; 5m cheaper with no person in the run (lean-long $0.160 vs $0.213 median), set for GithubMaster's own one-shot calls | 3, 4 |
| 12 | /clear at each task boundary instead of compaction; a code-written packet carries the work | cache, memory | `packet.state`; `cache.handoff` (idle note, in lean-long since 34632c4) | BUILT; RECEIPT for packet.state on task 4's session 2: $0.14-0.16 with it, $0.16-0.35 without, 4 runs each (`benchGHM.py --rent`, run 2026-11-28; ticket 15's five-run table read 'ranges touch') | 2, 5 |
| 13 | Compaction window sized for quality (context rot) as well as cost: 100k vs default | memory | `compact.window` (window 300,000, in lean-long) | BUILT; one live pair, 12.9% cheaper with it (ticket 10 row 14); no receipt | 2, 6 |
| 14 | A file read again unchanged costs one line | reads | `reads.once` | CUT 2026-11-23: 7 of 8,862 real reads qualified, no receipt (ticket 06); still listed in lean-deep by Max's ruling | 7 |
| 15 | A file read again changed returns only the diff against the copy already in context | reads | extend `reads.once` | IDEA, dead with #14 (shell repeats 2.7% of bytes, ticket 15) | 7, 8 |
| 16 | Outline first: a whole read of a big file is answered with its outline and line ranges | reads | `reads.outline` (in lean-deep) | BUILT | 7, 2 |
| 17 | Locate by card, read by line range | reads | `fractal.base` | BUILT | 2 |
| 18 | Code graph asked with a token budget before any file is opened | reads | `graphify query --budget` | BUILT | 9 |
| 19 | Read cap per call | reads | `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` in the preset | BUILT | - |
| 20 | Reads of generated and vendored folders denied (.venv, node_modules, graphify-out, caches) | reads | `reads.fence` (in lean-deep) | BUILT | 7 |
| 21 | Search results already returned in this context collapse to a line | reads | `reads.once` for Grep/Glob | IDEA, dead with #14 | 7 |
| 22 | Old tool results masked, not summarised (52% cheaper than raw at equal solve rate) | reads | Claude Code compaction; `clear_tool_uses` is reachable from Claude Code through `CLAUDE_CODE_EXTRA_BODY` (shell env or `--settings` file) | RESEARCH; seen live once 2026-11-24, CLI 2.1.331, haiku (r18): 8,541 tokens cleared, 3 of 6 codes recalled; a lead for the cold return only | 6, 10 |
| 23 | Shell output filtered per command | tool output | `rtk.base` | BUILT | - |
| 24 | Long output to a file, head and tail to the model | tool output | `trim.pointer` | BUILT | 11 |
| 25 | A failing pytest cut to its evidence; tracebacks kept whole | tool output | `trim.pointer` | BUILT | 1 |
| 26 | Never compress what another program reads, or exact-byte edit anchors (the paper's silent failures) | tool output | rule in every output piece | BUILT (they change only what the model sees) | 1 |
| 27 | Output cut that adds a turn is refused: judged by billed cost per success, not tokens | tool output | `--rent` on each output piece | BUILT (the measure) | 1 |
| 28 | Independent calls batched in one message: every turn re-sends the prefix | turns | preset step | BUILT (as a step) | 1 |
| 29 | Code mode: a repetitive job is one script, not N tool calls (one Anthropic case 150k -> 2k tokens) | turns | preset step; a `scripts/` habit | IDEA | 12 |
| 30 | Checks as one command (tests, lint, diff size) that prints one line each | turns | the repo's `tools/check.py` pattern | HAS (Autotrade.3) | 12 |
| 31 | The decider first: the cheapest falsifying test written before the build (Max's order 75) | turns, quality | preset step | IDEA | Max |
| 32 | Wide reading by a cheap subagent that returns a card, not files | turns, prefix | `CLAUDE_CODE_SUBAGENT_MODEL=haiku` | BUILT (env) | 2, 13 |
| 33 | Subagents told at start to return under N lines | output | `subagents.base` SubagentStart text | IDEA (extend) | 13 |
| 34 | Cheap model first, escalate on a predicted failure (SWE-Router) | routing | a preset that starts on haiku with a hand-off rule | IDEA | 14 |
| 35 | Whole subtasks to Codex | routing | codex plugin arm | IDEA (ticket 08) | - |
| 36 | No mid-task hand-off between models (the hand-off itself costs quality) | routing | `cache.keep` | BUILT | 14 |
| 37 | Every memory line carries a grade and its proof; S0 lines are trusted without re-reading | memory | memory.base fields | IDEA | Max (S0-S3) |
| 38 | Workflow memory: a solved task's steps distilled to a recipe, offered on a like task | memory, turns | `memory.recipes` (in lean-deep): Stop writes, UserPromptSubmit offers | BUILT | 15, 16 |
| 39 | Failure lessons become guards (GithubMaster's lab) | quality | incidents.txt -> guard | BUILT | 16, 17 |
| 40 | Memory notes scored by use; unused ones demoted from start to on-demand | memory, prefix | rent ledger over memory notes | IDEA | 18 |
| 41 | Layered memory: a small hot core always, details on demand | memory | indra / indra-corpus skills | HAS | Max |
| 42 | A ~1-2k context built per question from the raw files (33/36 vs 33/36 for 88.6k) | memory, reads | longrun `focus.py` | HAS | Max |
| 43 | One task, one session: the context stays short (context rot) | memory | preset step | BUILT (as a step) | 2 |
| 44 | Leave-one-out arms: a piece's saving is what its absence costs | measure | `--arm <preset>~<piece>` | BUILT | Max (rent ledger) |
| 45 | Rent ledger with ranges: RECEIPT only when the ranges part | measure | `--rent` | BUILT | Max, 1 |
| 46 | What a session carries before anyone types, by part | measure | `--startload` | BUILT | 1 |
| 47 | Whole-run usage read (`modelUsage`), not the post-compaction slice | measure | bench | BUILT | probe |
| 48 | Transcript miner: tools, skills and servers never called become candidates to cut | measure, prefix | `benchGHM.py --unused <repo>` | BUILT | probe |
| 49 | Terse answers | output | caveman (ceiling: output is ~15% of cost) | HAS | - |
| 50 | Tables and logs sent as images where digits survive | prefix, reads | sutra-glyph | HAS | Max |

## What the numbers say to build next

Output is ~15% of cost, tool output 3.3% in the largest study, the prefix and re-reads most of the rest (1, 7).
So the order is: the prefix (4, 5, 6, 8), re-reads (15, 16, 20, 21), turns (29, 31), then memory (37, 38, 40).

That order rested on the paper's numbers. Max's own transcripts (ticket 10, measured 2026-11-23 on 1,680 files)
put the cost elsewhere, so the build order by ticket 10's shares is (proposed 2026-11-28; shares are ticket 10's):
1. Idle returns, 10.4% of all cost (25.5% of the last 14 days): cache.handoff and its cold-return option; #12.
2. Compaction placement, up to about 32% (simulated), 12.9% in one live pair: repeat runs at several windows; #13.
3. Tool results, 47.8% of what a prompt grows from; Bash, Read and PowerShell results 24.9% of prompt tokens read:
   #22 as a cold-return lead, #16, #24 (trim.pointer, 1.8% as measured on the old 40+40-line code).
4. Subagents, 27.0%: #33 and #32.
5. Output 17.4% and thinking 13.3% of growth: an effort arm; #49.
6. The skill listing, 7.3% (5.6%) of prompt tokens read: #3 (Max's call on any skill cut).
7. Turns, a multiplier on cache reads (47.6%): #29, #31, #30.
8. The prefix rows #4, #5, #6, #8, #10: each under about 4% of start, small.
9. Memory #37, #40: near 0 of cost today; their worth is recall, which needs the memory exam, not the ledger.

## Sources

1. arXiv 2607.12161, Token Reduction Is Not Cost Reduction (2026): https://arxiv.org/html/2607.12161
2. Anthropic, Effective context engineering for AI agents: https://anthropic.com/engineering/effective-context-engineering-for-ai-agents
3. arXiv 2601.06007, Don't Break the Cache: https://arxiv.org/html/2601.06007v2
4. LangChain, Deep Agents prompt caching: https://langchain.com/blog/deep-agents-prompt-caching
5. Max's STATE_PACKET (C:/SLOPprotocols): "AUTO-REGENERATED, never hand-append"
6. arXiv 2508.21433, The Complexity Trap: https://arxiv.org/html/2508.21433v3
7. arXiv 2601.16746, SWE-Pruner: https://arxiv.org/html/2601.16746
8. arXiv 2608.20631, Weighted Memory Tree: https://arxiv.org/abs/2608.20631v1
9. arXiv 2606.11680, Organize then Retrieve: https://arxiv.org/pdf/2606.11680
10. Anthropic context editing: https://platform.claude.com/docs/en/build-with-claude/context-editing
11. arXiv 2510.00615, ACON: https://arxiv.org/abs/2510.00615
12. Anthropic, Code execution with MCP: https://www.anthropic.com/engineering/code-execution-with-mcp
13. arXiv 2601.14192, Toward Efficient Agents: https://arxiv.org/pdf/2601.14192
14. arXiv 2607.00053, SWE-Router: https://arxiv.org/abs/2607.00053
15. arXiv 2409.07429, Agent Workflow Memory: https://arxiv.org/pdf/2409.07429
16. arXiv 2605.30712, ExpGraph: https://arxiv.org/html/2605.30712
17. arXiv 2603.10600, Trajectory-Informed Memory Generation: https://arxiv.org/html/2603.10600
18. arXiv 2610.00010, Heavy-Tailed Memory Traces: https://arxiv.org/abs/2610.00010
"probe" = measured on this PC, 2026-11-23, recorded in ticket 15.
