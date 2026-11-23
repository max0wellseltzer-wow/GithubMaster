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
  prefix where it clears.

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
