type: result (session 4 of 4 from handoff 2026-11-25_0450: "cards")
status: open (2 waves of ticket 19's cards done; 59 cards untouched; 3 repairs; Max's experiment round)
files: `22-cards/` (arms.py, long.py, tally.py and every row)

# 22-cards: ticket 19's unbuilt cards, in waves, plus Max's stacked-lever round

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

## Headline (the thing that can be wrong)
| Arm (haiku, `claude -p`, plain copy of loadout/) | Task | Median list $ | vs bare | Right |
|---|---|---|---|---|
| bare | 7 lookups, 1 prompt | 0.00456 | - | 35/35 |
| lean stack: deny + no skills + 4 tools + effort low + no thinking + lean rule | same | 0.00127 | -72% | 35/35 |
| wild stack: the same + a 2-line system prompt in place of the default | same | 0.00088 | -81% | 35/35 |
| bare | 7-turn session, a big file read every turn | 0.01610 | - | 35/35 |
| lean stack | same | 0.00445 | -72% | 35/35 |
| wild stack (Bash only, replaced system prompt) | same | 0.00365 | -77% | 35/35 |
| sonnet bare vs sonnet + lean stack | 7 lookups | 0.05638 vs 0.01222 | -78% | 35/35 each |
Rows: `22-cards/round2.tsv`, `22-cards/long2.tsv`. 5 runs a side certify about two digits, no more.
Built from it: piece `loadout/kits/limit/budget/budget.lean` (install.py = the settings form for interactive sessions;
lean_p.py = the whole wild stack for headless runs). Each settings lever was seen reaching the request through a
logging proxy (effort "low", no thinking block, Skill gone and with it the skills listing).
**Not applied to GithubMaster:** the permission check refused this session writing `.claude/settings.json`. Max runs
`python loadout/kits/limit/budget/budget.lean/install.py .` to apply it.

## Single levers (screen, 3 runs each, runs 2-3, `22-cards/screen.tsv`): stacks beat every lever alone
-57% mintools, -29% no skills, -26% lean rule, -22% low+nothink, -15% low, -10% 5-minute cache, -8% no bundled
skills, -7% deny, -5% read/output caps, +3% no thinking, +7% trim.pointer as a hook, +13% API tool-result clearing
(USE_API_CONTEXT_MANAGEMENT), +17% auto memory off, +21% replaced system prompt alone (more turns). On top of the
lean stack, tool-result clearing + caps + trim made the long session worse (-65% against the stack's -72%): COSTS.
Cross-pollination is the result: the replaced system prompt costs alone and saves inside a stack.

## Wave 1: fixed prefix (5 cards)
| Card | Bin | Receipt |
|---|---|---|
| cache.static | COSTS (saves 0) | exclude-dynamic switch, 5 v 5: -0.04%. Cause found: the cloud container's "Scratchpad directory" line holds the session id at char 275 of a 26.8k-char block, so ~10.2k tokens are written fresh every start; the block sits after the prompt, so only repeated identical prompts (bench rows) pay it |
| cache.order | COSTS (saves 0) | SessionStart hook output lands after the user's prompt in the request (proxy capture), so its order cannot reach a cache across sessions |
| tools.ondemand | SAVES-KNOWN | the platform defers tools (ToolSearch); deny.tools/tools.lean already deny Artifact. New receipt, 5 v 5: -10% median, -13k cache read a request, 5/5 right both |
| ledger.turns | SAVES-KNOWN | budget.bill does it; run on this session's transcript |
| ledger.hookcost | SAVES-KNOWN | budget.bill does it; meter fault found and fixed (below) |
Tally: SAVES-NEW 0 / SAVES-KNOWN 3 / COSTS 2 / UNMEASURABLE 0 / OPEN 0.

## Wave 2: session length and helpers (4 cards)
| Card | Bin | Receipt |
|---|---|---|
| budget.dispatch (the whole loadout picked before the first request) | SAVES-NEW | budget.lean, table above: -72% long, -81% short |
| lab.clear (can stale tool results be cleared?) | COSTS | yes, USE_API_CONTEXT_MANAGEMENT turns on the API's clear_tool_uses; +13% short, in the stack +25% over the stack |
| budget.helpers | OPEN-WITH-DECIDER | the meter half is budget.bill's helpers line; decider: one real helper transcript priced beside its lead |
| cache.same | OPEN-WITH-DECIDER | decider: a transcript where the cache broke at start because the tool list changed (this session: never) |
Tally: SAVES-NEW 1 / SAVES-KNOWN 0 / COSTS 1 / UNMEASURABLE 0 / OPEN 2.

## Repairs, filed apart (bugs, not levers)
- trim.pointer cut a markdown file printed with cat to "its failures" when it named FAILED and "3 passed": a test
  run now needs pytest's own summary line among the last three lines. New selftest case fails on the old code.
- The Stop gate sent every session back up to 8 times: budget.fresh's and packet.receipts' selftests failed inside a
  hook's CLAUDE_PROJECT_DIR. A headless "say ok" in GithubMaster ran 26 requests and never ended.
- budget.bill billed a PreToolUse decision's JSON stdout as context bytes (3,596 bytes that never entered).

## Single point of failure: the meter
Lean stack, short task, under three weightings: list -72%, cache read at 0.05 -72%, 5-minute writes -70%; wild stack
-81% / -80% / -79%. The saving does not hang on the weights: it comes from fewer tokens and fewer turns.
Missing: no skeptic session has tried to refute this; tasks are lookups (no hard coding, no edits); one model family
per row; the scratchpad-line write rides on every bench row alike.

## Next decider
A hard coding task with tests and headroom (bare right about 3 in 10), 5 v 5, lean stack vs bare: if low effort and
no thinking lose right answers there, the interactive piece keeps the tool cuts and drops those two levers.
Then a skeptic session told to refute the -72%. The 59 untouched cards of ticket 19 wait behind that.
