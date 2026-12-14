type: results ticket
status: written 2026-12-04 by the cloud session 012R3Cnd (branch f-panel); every piece placed; slots 11 and 12 hold no piece in any preset
ticket: 39, the panel filled (workshop/bench/panelGHM.py: the twelve-slot panel of loadout/presets/use)

# The panel filled: results

## Goal anchor

Max's words, verbatim: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers
still right, proven 5 v 5."

## What was asked, and the answer in one line

Place every piece the panel's table did not name, make "unplaced" a printed count, run the panel on the presets in
use and say which slots they leave empty and what could fill them. Answer: 88 pieces placed (215 of 215, 0 unplaced);
slot 9 (proof before the stop) is empty in 8 of 10 presets, and slots 11 (one goal) and 12 (spend measured and capped)
hold no piece in any of the 10: the 6 presets that "fill" them do it with a setting that switches a feature OFF.

## Results

| What | Value | Command (from the worktree root) |
|---|---|---|
| pieces placed before (origin/master 4aa7bbe4) | 127 of 215, 11 preset keys not placed | `python -B workshop/bench/panelGHM.py --selftest` at 4aa7bbe4 |
| pieces placed now | `PANEL OK (pieces placed: 215 of 215, unplaced: 0; 10 presets, 0 preset keys not placed)` | `python -B workshop/bench/panelGHM.py --selftest` |
| pieces placed by this ticket | 88 (54 in a slot, 34 in `[]`) | `git diff -U0 4aa7bbe4 -- workshop/bench/panelGHM.py` (rows counted in the table below) |
| of the 88, by slot | 1: 3, 2: 6, 3: 4, 4: 5, 5: 6, 6: 10, 7: 1, 9: 16, 11: 2, 12: 4 (a piece can fill two) | same diff |
| settings key placed | `skillListingMaxDescChars` -> slot 1 (its own note in lean-skeleton.json: the listing cut to 250 chars) | `python -B workshop/bench/panelGHM.py --selftest` |
| slot empty in most presets | slot 9, empty in 8 of 10 (only ship-guarded and sure-quality fill it) | `python -B workshop/bench/panelGHM.py` |
| presets with a PIECE (not a setting) in slot 11 / slot 12 | 0 of 10 / 0 of 10 | the one-liner under "The finding" |
| presets whose slot 11 / 12 is filled only by an OFF setting | 6 / 6 (`CLAUDE_CODE_GOAL_CHECKIN_MINUTES: "0"`, `awaySummaryEnabled: false`) | `grep -h '"awaySummaryEnabled"\|"CLAUDE_CODE_GOAL_CHECKIN_MINUTES"' loadout/presets/use/*.json \| sort \| uniq -c` |
| selftest mutations (scratch copy outside the repo) | 11 of 11 caught (exit 1): the first 4, then the second reader's 7 | see "What the selftest can catch" and "Second reader" |

## What changed in panelGHM.py

- The PIECE table names all 215 pieces, each row in its kit folder's group (new groups: kits/guide, kits/mirror,
  kits/watch; group headers list the new folders). Every slot was chosen from the piece's install.py docstring.
- `candidates(slot, used)`: the pieces placed in a slot that no preset in use names.
- The panel's first line is `pieces placed: N of M, unplaced: K` (and names them when K > 0). A new section lists,
  for every slot empty in at least one preset, the pieces that could fill it, most-empty slot first.
- One function, `placed_line`, writes the "pieces placed: N of M, unplaced: K" line; the panel's first line and the
  selftest's PANEL OK line both print it, so the two counts cannot disagree. An unplaced piece is still a report,
  not a fault (the table's own rule).
- `panel(presets, table)` takes the table, and the selftest runs the panel itself on two fixture presets with one
  piece cut from a copy of the table (see "Second reader").
- SETTINGS places `skillListingMaxDescChars` (slot 1).

## The finding: empty slots, and what exists to fill them

Presets with a piece (not an env or settings key) in each slot, from
`python -B -c "import sys; sys.path.insert(0,'workshop/bench'); import panelGHM as P; ps=P.load_presets(); [print(n, sum(1 for p in ps if any(x in P.PIECE for x in P.fills(p)[n]))) for n in P.SLOTS]"`:
1: 9, 2: 10, 3: 10, 4: 9, 5: 10, 6: 8, 7: 3, 8: 5, 9: 2, 10: 6, 11: 0, 12: 0 (of 10).

By slot, the pieces placed there that no preset in use names (the panel's own section):

| Slot | Empty in (panel) | Pieces that could fill it |
|---|---|---|
| 9 proves an answer before the stop | 8 of 10 | bisect.gallop, chaos.env, claims.answers, conflict.markers, docs.commands, golden.snap, ledger.cite, ledger.record, ledger.refs, ledger.run, logs.append, mutate.flip, packet.receipts, rebuild.judge, stop.decider, tests.autotest, tests.flaky, tests.syntax, trim.predict, trim.quiet, twice.diff |
| 11 keeps one goal | 4 of 10 (truly 10 of 10: see above) | goal.line, scope.path, watch.mood |
| 12 measures and caps spend | 4 of 10 (truly 10 of 10) | budget.bill, budget.cap, budget.count, budget.dead, budget.meter, budget.price, budget.window, index.count, ledger.armer, ledger.control, ledger.warm, recall.exam, timebox.minutes |
| 7 shortens what Claude writes | 4 of 10 | caveman.core, caveman.gate, caveman.later, caveman.style, caveman.sub, recall.sugram, skills.forced, trim.checkline |
| 10 when the session gets long | 4 of 10 | budget.dead, budget.fresh, compact.drop, compact.seal |
| 8 which model does which step | 3 of 10 | budget.lean, caveman.sub, route.allowance |
| 6 memory across a /clear | 2 of 10 | capsule.date, memory.cloud, memory.indra, obsidian.base+canvas, obsidian.base+dash, owner.todo, packet.delta, packet.handbrief, prompts.log, recall.again, recall.focus, recall.ledger, recall.situate, recent.files, shutdown.stub, shutdown.stub+ask, watch.since, watch.todos |
| 4 cuts turns | 1 of 10 | antigram.base, bisect.gallop, breaker.trip, loop.cycle, recall.again, stop.decider, tests.flaky, tests.prefetch, tests.syntax, watch.ci, watch.selfmood |

Plainly: the goal is "answers still right", and 8 of 10 presets carry nothing that checks an answer before the stop,
while 21 pieces that do exist. No preset carries goal.line or any budget.* meter or cap. The four presets empty in
7, 10, 11 and 12 together are deep-read, lean-deep, ship-guarded and solo-recall (the matrix below).

## The panel, per preset (`python -B workshop/bench/panelGHM.py`, whole output)

```
pieces placed: 215 of 215, unplaced: 0

slot  deep-read      lean-bone      lean-deep      lean-lang      lean-long      lean-short     lean-skeleton  ship-guarded   solo-recall    sure-quality 
   1  x              x              x              x              x              x              x              x              x              x               what shrinks the start
   2  x              x              x              x              x              x              x              x              x              x               what limits reads
   3  x              x              x              x              x              x              x              x              x              x               what shortens tool output
   4  .              x              x              x              x              x              x              x              x              x               what cuts turns
   5  x              x              x              x              x              x              x              x              x              x               what keeps the cache
   6  x              x              x              x              x              x              x              .              .              x               what carries memory across a /clear
   7  .              x              .              x              x              x              x              .              .              x               what shortens what Claude writes
   8  x              .              x              x              x              x              x              .              .              x               which model does which step
   9  .              .              .              .              .              .              .              x              .              x               what proves an answer before the session stops
  10  .              x              .              x              x              x              x              .              .              x               what happens when the session gets long
  11  .              x              .              x              x              x              x              .              .              x               what keeps one goal (added: the twelve-slot protocol)
  12  .              x              .              x              x              x              x              .              .              x               what measures and caps spend (added: the twelve-slot protocol)

EMPTY slots, counted over the presets (x = filled, . = empty):
  slot  9 (what proves an answer before the session stops): empty in 8 of 10
  slot  7 (what shortens what Claude writes): empty in 4 of 10
  slot 10 (what happens when the session gets long): empty in 4 of 10
  slot 11 (what keeps one goal (added: the twelve-slot protocol)): empty in 4 of 10
  slot 12 (what measures and caps spend (added: the twelve-slot protocol)): empty in 4 of 10
  slot  8 (which model does which step): empty in 3 of 10
  slot  6 (what carries memory across a /clear): empty in 2 of 10
  slot  4 (what cuts turns): empty in 1 of 10

Pieces that could fill an empty slot (placed there, in no preset in use), most-empty slot first:
  slot  9 (empty in 8): bisect.gallop, chaos.env, claims.answers, conflict.markers, docs.commands, golden.snap, ledger.cite, ledger.record, ledger.refs, ledger.run, logs.append, mutate.flip, packet.receipts, rebuild.judge, stop.decider, tests.autotest, tests.flaky, tests.syntax, trim.predict, trim.quiet, twice.diff
  slot  7 (empty in 4): caveman.core, caveman.gate, caveman.later, caveman.style, caveman.sub, recall.sugram, skills.forced, trim.checkline
  slot 10 (empty in 4): budget.dead, budget.fresh, compact.drop, compact.seal
  slot 11 (empty in 4): goal.line, scope.path, watch.mood
  slot 12 (empty in 4): budget.bill, budget.cap, budget.count, budget.dead, budget.meter, budget.price, budget.window, index.count, ledger.armer, ledger.control, ledger.warm, recall.exam, timebox.minutes
  slot  8 (empty in 3): budget.lean, caveman.sub, route.allowance
  slot  6 (empty in 2): capsule.date, memory.cloud, memory.indra, obsidian.base+canvas, obsidian.base+dash, owner.todo, packet.delta, packet.handbrief, prompts.log, recall.again, recall.focus, recall.ledger, recall.situate, recent.files, shutdown.stub, shutdown.stub+ask, watch.since, watch.todos
  slot  4 (empty in 1): antigram.base, bisect.gallop, breaker.trip, loop.cycle, recall.again, stop.decider, tests.flaky, tests.prefetch, tests.syntax, watch.ci, watch.selfmood

What fills each slot, per preset:
- deep-read
     1 what shrinks the start: plugins.lean, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.herdr, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: trim.pointer, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS, BASH_MAX_OUTPUT_LENGTH
     4 what cuts turns: EMPTY
     5 what keeps the cache: cache.keep
     6 what carries memory across a /clear: memory.base, obsidian.base
     7 what shortens what Claude writes: EMPTY
     8 which model does which step: CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_MODEL_FORCE
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: EMPTY
    11 what keeps one goal (added: the twelve-slot protocol): EMPTY
    12 what measures and caps spend (added: the twelve-slot protocol): EMPTY
- lean-bone
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, skills.skeleton, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, autoMemoryEnabled
     7 what shortens what Claude writes: skills.skeleton, outputStyle
     8 which model does which step: EMPTY
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: compact.window, compact.base
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
- lean-deep
     1 what shrinks the start: tools.lean, plugins.lean, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, reads.once, reads.outline, reads.fence, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, memory.recipes
     5 what keeps the cache: cache.keep
     6 what carries memory across a /clear: packet.state, memory.recipes
     7 what shortens what Claude writes: EMPTY
     8 which model does which step: CLAUDE_CODE_SUBAGENT_MODEL
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: EMPTY
    11 what keeps one goal (added: the twelve-slot protocol): EMPTY
    12 what measures and caps spend (added: the twelve-slot protocol): EMPTY
- lean-lang
     1 what shrinks the start: tools.lean, plugins.lean, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, autoMemoryEnabled
     7 what shortens what Claude writes: skills.lang, CAVEMAN_DEFAULT_MODE, outputStyle
     8 which model does which step: subagents.base, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: compact.base
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
- lean-long
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, autoMemoryEnabled
     7 what shortens what Claude writes: outputStyle
     8 which model does which step: subagents.base, subagents.lean, run.lean, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: compact.window, compact.base, compact.indra
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
- lean-short
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, autoMemoryEnabled
     7 what shortens what Claude writes: outputStyle
     8 which model does which step: subagents.base, subagents.lean, run.lean, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: compact.window, compact.base, compact.indra
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
- lean-skeleton
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, skills.skeleton, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, autoMemoryEnabled
     7 what shortens what Claude writes: skills.skeleton, outputStyle
     8 which model does which step: subagents.base, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: compact.window, compact.base
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
- ship-guarded
     1 what shrinks the start: skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules
     5 what keeps the cache: cache.keep
     6 what carries memory across a /clear: EMPTY
     7 what shortens what Claude writes: EMPTY
     8 which model does which step: EMPTY
     9 what proves an answer before the session stops: layout.project, gate.base, sweep.project, rules.base, dupes.graph, dupes.clones, rebuild.island, rebuild.notice
    10 what happens when the session gets long: EMPTY
    11 what keeps one goal (added: the twelve-slot protocol): EMPTY
    12 what measures and caps spend (added: the twelve-slot protocol): EMPTY
- solo-recall
     1 what shrinks the start: deny.tools, plugins.lean, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules
     5 what keeps the cache: cache.keep
     6 what carries memory across a /clear: EMPTY
     7 what shortens what Claude writes: EMPTY
     8 which model does which step: EMPTY
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: EMPTY
    11 what keeps one goal (added: the twelve-slot protocol): EMPTY
    12 what measures and caps spend (added: the twelve-slot protocol): EMPTY
- sure-quality
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, memory.tiers, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction, skillListingMaxDescChars
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, tests.lastfail, memory.errors, memory.recipes, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, cache.handoff, promptCacheTtl
     6 what carries memory across a /clear: packet.state, memory.base, memory.graph, memory.tiers, memory.clock, memory.decay, memory.changelog, decide.log, memory.fractal, memory.errors, compact.rejected, memory.recipes, autoMemoryEnabled
     7 what shortens what Claude writes: outputStyle
     8 which model does which step: subagents.base, subagents.lean, run.lean, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: claims.tests, claims.files, review.diff, lift.changed, lift.decider, tests.near, deep.check
    10 what happens when the session gets long: compact.window, compact.base, compact.indra, compact.probe, cache.handoff
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
```

## Every piece placed by this ticket, with its slots (88)

Slots: 1 start, 2 reads, 3 tool output, 4 turns, 5 cache, 6 memory across /clear, 7 what Claude writes, 8 model per
step, 9 proof before the stop, 10 long session, 11 one goal, 12 spend measured and capped. `[]` = outside the twelve,
the reason in the comment. Read from each install.py docstring, not the name.

| Folder | Piece | Slots | What it does (the table's comment) |
|---|---|---|---|
| checks/claims | claims.answers | [9] | Stop hook: a question the owner asked this turn is not left unanswered |
| checks/claims | claims.files | [9] | Stop hook: "I created x" is not said about a file that does not exist |
| checks/claims | claims.tests | [9] | Stop hook: "tests pass" is not said without a test run after the last edit |
| checks/conflict | conflict.markers | [9] | a gate line: no merge-conflict marker left in a tracked file |
| checks/docs | docs.commands | [9] | a command written in a .md file is checked when the file is written |
| checks/logs | logs.append | [9] | a gate line: a listed file never loses a line it had at HEAD |
| checks/review | review.diff | [9] | Stop hook: 20+ lines since the last review, a fresh helper reviews the diff |
| checks/sweep | sweep.hookfiles | [] | hook files under .claude/ kept out of git status; housekeeping, not a slot |
| checks/sweep | sweep.pycache | [] | __pycache__ removed after Python runs; housekeeping, not a slot |
| guards/bigwrite | bigwrite.cap | [] | a Write over 1 MB or of binary is refused; a safety, not a slot |
| guards/cut | cut.ask | [] | a big cut or a weakened test goes to the owner's permission prompt; a safety |
| guards/envdump | envdump.refuse | [] | a shell command that would print secrets is refused; a safety |
| guards/mainpush | mainpush.refuse | [] | git push to main or master is refused; a safety |
| guards/secrets | secrets.write | [] | an edit that would put a secret in the repo is refused; a safety |
| kits/find/coupling | coupling.git | [2] | an edit names the files that usually change with it: found without a search |
| kits/find/entropy | entropy.zlib | [2] | flags generated, minified and data files a session should not read whole |
| kits/find/firstlook | firstlook.repo | [2] | one-screen orientation for a repo, on demand: a look without reading files |
| kits/find/gravity | gravity.fanin | [2] | ranks code files by how many import them, on demand: where to read first |
| kits/find/index | index.sessions | [2] | where a past session saw a line: its turn comes back, not a re-read of the file |
| kits/find/orphans | orphans.unref | [] | lists files no other file names, on demand; a repo-health report, not a slot |
| kits/find/recent | recent.files | [6] | a new session (and after /clear) is shown the files touched last |
| kits/find/words | words.coined | [] | lists backticked terms the README does not define, on demand; a docs check |
| kits/find/recall | recall.again | [6, 4] | a first prompt an earlier session answered is handed that answer |
| kits/find/recall | recall.exam | [12] | WIN, LOSS or TIE for two recall arms from the bench (a bench check) |
| kits/find/route | route.card | [2] | a helper's patch to the fractal cards, checked: the next reader reads the card |
| kits/guide/guide | guide.steps | [] | a how-to prompt is told to answer in numbered steps: longer on purpose, not a slot |
| kits/guide/guide | guide.terms | [] | README-defined words explained when a prompt uses them; a guide, not a saving |
| kits/guide/guide | guide.why | [] | why a file exists, from git history, on demand; a guide, not a slot |
| kits/guide/guide | guide.whyline | [] | why some lines exist, from git blame, on demand; guide.why's twin |
| kits/limit/budget | budget.startgate | [1] | fails when a preset's start bytes pass its budget: the start capped |
| kits/limit/cache | cache.freeze | [5] | a session well under way asks before editing a file its prompt prefix is made of |
| kits/limit/cache | cache.headless | [5] | claude -p without the per-machine prompt sections: the same start, the cache holds |
| kits/limit/cache | cache.price | [5] | says what breaking the warm cache costs before /compact, /model or a tool change |
| kits/limit/cache | cache.startfile | [5] | warns once a file before an edit rewrites a file loaded at start |
| kits/limit/cache | cache.tail | [5] | one place for changing text, with the prompt, capped: the prefix stays the same |
| kits/limit/breath | breath.commit | [] | after 8 turns of uncommitted work, told to commit a savepoint; an undo, not a slot |
| kits/limit/dry | dry.switch | [] | a read-only switch for the checkout, ended by the owner; a safety |
| kits/limit/plugins | plugins.drift | [] | an edit a plugin is built from says which plugin to rebuild; a build note |
| kits/limit/scope | scope.path | [11] | a prompt `scope: <path>` limits the session's edits to that path: one area kept |
| kits/limit/slow | slow.background | [] | a command that took over 100 s goes to the background; wall time, not a slot |
| kits/limit/timebox | timebox.minutes | [12] | `timebox: <minutes>` caps the session's time; past it every prompt says wrap up |
| kits/limit/tools | tools.noskill | [1] | the Skill tool denied: the skills listing leaves every start (its docstring: -54%) |
| kits/limit/wip | wip.cap | [] | too many uncommitted files, no new file is touched; a cap on open work, a safety |
| kits/mirror/mirror | mirror.agents | [] | this workspace's rules as a block for AGENTS.md; for other agents, not a slot |
| kits/remember/memory | memory.cloud | [6] | says each turn which memory notes a cloud session would lose: memory kept |
| kits/remember/memory | memory.fractal | [6] | the owner's rulings kept at four sizes, said again, given back after a compaction |
| kits/remember/capsule | capsule.date | [6] | `capsule: <date> <message>` is shown to a later session on or after that date |
| kits/remember/decide | decide.log | [6] | `decide: <text>` goes to docs/decisions.md; new sessions are shown the last five |
| kits/remember/owner | owner.todo | [6] | what the owner was asked to do is kept and shown again |
| kits/remember/prompts | prompts.log | [6] | the last 30 prompts kept; after /clear or a compact the last three come back |
| kits/remember/recipe | recipe.bash | [] | the shell commands that worked, replayable as a script by the owner; a record |
| kits/remember/rescue | rescue.reflog | [] | after a command that throws work away, the way back is said; an undo |
| kits/remember/tombstone | tombstone.names | [] | a Write that recreates a deleted file gets a warning; a safety, never refuses |
| kits/remember/undo | undo.edit | [] | each file copied aside before a Write or Edit; an undo, not a slot |
| kits/shrink/ansi | ansi.strip | [3] | shell output without its color codes and progress-bar rewrites |
| kits/shrink/briefs | briefs.base | [1, 5] | every SessionStart hook under one runner and one byte budget, stable text first |
| kits/shrink/caveman | caveman.steps | [] | a how-to prompt gets numbered literal steps: longer on purpose, not slot 7 |
| kits/shrink/caveman | caveman.style | [7] | the Max output style: short, plain, exact, replacing Concise |
| kits/shrink/glossary | glossary.compile | [3] | a short code for each long string tool outputs repeat, told once at start |
| kits/shrink/json | json.skeleton | [3] | a big JSON output reaches the session as its keys, types and lengths |
| kits/shrink/trace | trace.frames | [3] | a Python traceback with its own frames whole and the library frames counted |
| kits/test/chaos | chaos.env | [9] | a tool: what a command quietly depends on (time zone, locale, seed, cwd, HOME) |
| kits/test/deep | deep.check | [9] | at a stop, changed files' tests run twice and against flipped operators |
| kits/test/golden | golden.snap | [9] | a command's output stored in tests/golden/, rechecked before every session end |
| kits/test/ledger | ledger.armer | [12] | does a saver's hook act on planted waste and stay quiet on none (a bench check) |
| kits/test/ledger | ledger.control | [12] | the bench's verdict with a STALE or fresh mark on the control (a bench check) |
| kits/test/ledger | ledger.refs | [9] | each exam sheet's reference solution run again: the exam's answers are right |
| kits/test/ledger | ledger.run | [9] | one command appends a run and its decision to the ledger |
| kits/test/mutate | mutate.flip | [9] | a tool: flips operators one at a time to find logic the tests do not check |
| kits/test/tests | tests.flaky | [9, 4] | a failed test run is run once more; passing then, it is called flaky: no hunt |
| kits/test/tests | tests.lastfail | [4] | a new session is told which tests failed last and how to rerun them first |
| kits/test/tests | tests.near | [9] | reading a Python file names the tests that cover it, once |
| kits/test/twice | twice.diff | [9] | a tool: runs a command twice and shows what differs (nondeterminism) |
| kits/watch/watch | watch.age | [] | how old each folder's lines are, on demand; a report for the owner |
| kits/watch/watch | watch.authors | [] | who knows what, bus factor 1 flagged, on demand; a report for the owner |
| kits/watch/watch | watch.churn | [] | files that change most and are biggest, on demand; a report for the owner |
| kits/watch/watch | watch.ci | [4] | at start, why CI failed on HEAD in one line: no turns spent finding it |
| kits/watch/watch | watch.merge | [] | the owner is told when the PR can be merged and what it ships; for the owner |
| kits/watch/watch | watch.mood | [11] | the owner sounds frustrated or repeats: stop, restate the ask, change approach |
| kits/watch/watch | watch.retro | [] | a weekly retro of commits, hot files and reverts, on demand; for the owner |
| kits/watch/watch | watch.reverts | [] | what was tried and backed out, on demand; a report for the owner |
| kits/watch/watch | watch.rhythm | [] | a weekday by hour grid of when commits happen, on demand; for the owner |
| kits/watch/watch | watch.selfmood | [4] | replies that keep apologizing or agreeing are sent back once to change approach |
| kits/watch/watch | watch.silence | [] | after 5 silent minutes the session tells the owner what it is doing; for the owner |
| kits/watch/watch | watch.since | [6] | a new session is told which commits arrived since the last one ended |
| kits/watch/watch | watch.swallowed | [] | hooks whose errors were swallowed are named at start; a setup fault, not a slot |
| kits/watch/watch | watch.timeline | [] | a sparkline of commits per day, on demand; a report for the owner |
| kits/watch/watch | watch.todos | [6] | a new session is told which TODO lines the last 10 commits added |

## What the selftest can catch

Mutations in a scratch copy outside the repo (its loadout/ a link to this worktree's), each run with `--selftest`,
each exit 1: (1) `candidates` ignores the pieces in use -> "candidates kept a piece in use"; (2) `candidates` takes
`slot not in slots` -> "candidates(11) lost goal.line", "candidates gave a piece of another slot"; (3) `coverage`
reads the global table, not its argument -> "coverage missed a piece removed from the table", "unplaced count is not
1 with one piece cut"; (4) goal.line given `[]` -> "candidates(11) lost goal.line". Unmutated: exit 0. These four
were run again on the file after the second reader's fixes: 4 of 4 exit 1. The 7 mutations of the second reader
are under "Second reader".

## Second reader

A skeptic reviewed commit 7c743643 and sent three findings. Each was reproduced with its own command in a scratch
copy (`git archive HEAD`) before anything was changed: all three were real (each mutation left `--selftest` at exit 0;
under the third, budget.dead dropped out of the panel's slot-12 candidate line).

| Finding | Reproduced | What was done |
|---|---|---|
| panel() is never run by the selftest: its "unplaced" line and candidate section can break unseen | yes, 5 mutations exit 0 | The selftest calls `panel()` on two fixture presets (one uses goal.line, one trim.pointer) with one piece cut from a copied table, and checks: line 1 equals the expected "pieces placed: N of M, unplaced: K (names)"; every slot shows "empty in 1 of 2" or "empty in 2 of 2" as it should; a candidate line for all 12 slots; goal.line is not offered for its own slot while the other slot-11 pieces are. |
| the printed unplaced count is unchecked and can contradict "N of M placed" | yes, exit 0 printing "214 of 215 ... 0 unplaced" | New `placed_line()` builds the count line from one `coverage()` result; the panel and the PANEL OK line both print it, and the panel check above pins it. |
| candidates() tested only on single-slot pieces | yes, exit 0, budget.dead lost from slot 12 | The selftest checks every (piece, slot) pair of the table against `candidates(slot)`, and budget.dead in `candidates(12)` by name. |

The 7 mutations, rerun on the fixed file (scratch copy, `--selftest`), each exit 1 / PANEL FAILED: panel line
hard-coded to `unplaced: 0`; panel's `used = set()`; empties counter inverted; candidate section cut to the first 3
slots; `missing` forced to `[]` in the count line; watch.todos row removed plus the printed count forced to 0;
`candidates` keeps only a piece's first slot. The panel's whole output on the real presets is byte-for-byte the same
as before the fixes (`diff` of the two outputs: no difference), so every number in the sections above stands.

## What is a result and what is a lead

- Result (counted by code): 215 of 215 pieces placed, 0 unplaced, 0 preset keys unplaced; the matrix and the
  empty-slot counts; no preset in use names a piece of slot 11 or 12; 6 presets set the two keys that "fill" those
  slots to off.
- Lead (judgment): each of the 88 placements is a reading of one docstring; another reader could move some. The
  ones I was least sure of: scope.path and watch.mood as slot 11; timebox.minutes as 12; recall.exam, ledger.armer,
  ledger.control as 12 (the table's own "bench check" precedent, ledger.warm); tests.near, chaos.env, mutate.flip,
  twice.diff as 9 (tools a session must choose to run); guide.*, caveman.steps and watch.silence as `[]`.
- Lead: that filling an empty slot saves tokens or keeps answers right. The panel says what a preset SETS, not what
  a piece does on the bench. Nothing here was run on the bench.

## Single weakest point

The ENV and SETTINGS tables place a key by its NAME, not its value: `CLAUDE_CODE_GOAL_CHECKIN_MINUTES: "0"` turns the
goal check-in off and still "fills" slot 11; `awaySummaryEnabled: false` turns a summary off and still "fills"
slot 12 (and an away summary is not a spend meter in the first place). So the panel shows slots 11 and 12 filled in 6
presets where nothing fills them. I left those two tables as they were (not my task's rows); the counts above that
say 0 of 10 are by pieces only.

## Next decider

Put one slot-9 piece and goal.line into a lean preset (lean-skeleton is the cheapest candidate) and run the bench
5 v 5 against the same preset without them: if the answers-right count does not move and the cost rises, slot 9 is
empty on purpose and the panel should say so; if answers-right rises, slot 9 is the missing component. Cheaper first
check: make ENV/SETTINGS value-aware (a key set to 0 or false fills nothing) and see the matrix change.

## Not verified

- Any placement against what the piece's code does (docstrings only; no hook was run).
- Whether any of the candidate pieces works inside a preset (no install, no bench run, no paid run: $0 spent).
- Whether presets outside loadout/presets/use (the experiments) leave the same slots empty.
- Whether the Claude Code settings named above behave as their names say (not checked against the docs).
- `benchGHM.py --map` (the integrator runs it).
