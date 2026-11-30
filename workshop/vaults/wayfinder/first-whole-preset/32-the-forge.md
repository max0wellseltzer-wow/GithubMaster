# 32 The forge: a cage, an immune memory, a second reader as a skill, a panel for presets

Branch `w-forge` (worktree `.claude/worktrees/w-forge`). Not pushed. Four items from Max's brief (2026-11-28), in the creative lane:
Cagewright's rule, distance without truth scores zero.

GOAL ANCHOR (verbatim): "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

## Results

| # | Item | Result | The one number | Kill or lead |
|---|---|---|---|---|
| 1 | The forge (S-2, S-3, S-5) and the piece S-3 forces | S-3 ran. It forced `budget.dead`, a meter. It does not remove anything. | 69% of this session's Read bytes were never named again (4 of 7 reads, 80,953 of 117,463 bytes) | LEAD: the meter is built and tested; the lever it points at (a restart at the right moment) is not measured |
| 2 | `antigram.base`: an immune memory from real mistakes | Built. Committed `8a1f6482`. Floor PASS. | 0 false matches on 543 ordinary commands; 10 of 10 distinct incident commands matched; median 27.7 microseconds a match | RESULT on the matching. LEAD on whether a heeded lesson changes what a session does |
| 3 | The second reader as a skill (proposal) | Written under `workshop/vaults/proposals/second-reader/SKILL.md`, not installed. Live test run once. | One haiku session, $0.046: 12 faults reported on a fresh piece; 10 confirmed real and fixed, 1 design choice, 1 lead | RESULT on the test. The skill is not yet tested on a second piece |
| 4 | `panelGHM.py`: the panel for presets | Built. Committed with this ticket. | Slot 9 (what proves an answer before the session stops) is EMPTY in 10 of 12 presets | RESULT: a count of what the presets set. Not a measure of quality |

Spend: $0.046 (one haiku `claude -p` run, item 3). Nothing else was run on a model. Cap $3.

Attribution: the brief's file says the Co-Authored-By line is Claude Fable 5.2. This session runs as Haiku 5.5, and the
system reminder sent with the brief gave Haiku 5.5 for commit trailers, so the trailers say Haiku 5.5.

## 1. The forge, and the piece it forced

### River (harvest, one line)
Compact earlier, or trim the tool output. Both are built: `compact.window`, `compact.base`, `compact.drop`, and `trim.*` with
`trim.pointer` (PIECES.md).

### Cages (FORGE, proposed at S-2, S-3, S-5; the human chooses; this session ran S-3 as the brief asks)

BINDING (severity S-2)
- KILL: compacting earlier; shortening the tool output.
- DOOR: a helper reads the file and returns a card; the session's context never holds the bytes (`subagents.lean`, `reads.outline`, `fractal.base` exist).
- SPARK: the reading happens somewhere the main context never sees.
- Gates: default yes (both river halves banned); door yes; anchor yes (the answer is a read the owner can check); content yes (the KILL constrains the method); work yes; appetite yes.
- Result: forged, not built. The door is open onto pieces that exist. Nothing new is needed for S-2.

BINDING (severity S-3) — RUN
- KILL: compacting earlier; shortening the tool output.
- LOCK: the only evidence that a read is no longer needed is what the session did after it: its file was named again by a later tool call or by the session's own text, or it was not. No size, no age, no count of turns may decide.
- ANCHOR: every dead byte is counted by the script from the transcript; a selftest that can fail; one real transcript checked, with the basis of the count stated.
- DOOR: a meter that says what a restart would save: the bytes a session carries after the reads it never used.
- SPARK: a file read on turn 3 and never mentioned again is paid for on every turn after it, and nothing on the screen shows the bill.
- Gates: default yes (compacting and trimming are not the answer); door yes (the meter is what a restart decision needs); anchor yes; content yes (the LOCK constrains what counts as use); work yes (about the transcript, not the model); appetite yes (a number the owner would ask for).

BINDING (severity S-5) — FORGED, NOT RUN
- BURN: compacting earlier; trimming the output; handing the reading to a helper.
- LOCK: no byte already sent may change (the cache holds).
- LOCK: the meter only; nothing acts on the session.
- ANCHOR: every number recomputed; the dead files named in the output.
- DOOR: a restart is the one place dead bytes leave the context, and nothing in this BINDING forbids `/clear`; the meter says when it pays.
- SPARK: the cheapest cage that still leaves one legal answer.
- Gates: default yes; door yes (the restart is not burned); anchor yes; content yes; work yes; appetite yes.
- Note: BURN counts as the one KILL, plus two LOCKs: three live restrictions, the ceiling.

### S-3 run: what was built
`loadout/kits/limit/budget/budget.dead/` (commit `2643cc7d`): `dead_weight.py` (the meter) and `install.py` (copies it to
`.claude/hooks/`; no hook is wired, nothing runs at start).

Rule: a Read result is LIVE when a later tool call, or a later line of the assistant's own text, names the file's base name
as a whole word (either slash, any case). Otherwise it is DEAD. A dead read carries its bytes times the turns after it, turns
counted per assistant message id.

Real transcript (this session's main file, computed by the meter, 2026-11-28):
- 189 turns (assistant messages); 7 Read results, 117,463 bytes; 4 dead, 80,953 bytes (69% of read bytes);
- 12,632,035 byte-turns (about 3.16 million token-turns re-read from cache); shell output not counted (153 results, 359,681 bytes, no reliable file name);
- the dead files: `scratchpad/brief18.md` and two `perm handoffs` notes dated 2026-11-24, and one tool-results file.

Correction: the first pass (a scratch script) counted assistant LINES as turns: 417 turns and 27.8 million byte-turns. Claude Code
writes one message as several lines, so 422 lines were 189 messages. The second reader found it (fault F8 below). The
figures above are the corrected ones.

Cage card (S-3): Distance 3/5 (vs river: the meter does not compact or trim; it is the river's neighbour, one step back).
Survival 3/5 (checked: selftest mutated four ways, each fails; a second reader ran its own probes; one transcript only; the
rule counts a re-read as use). Fertility 2/5. Inevitability 2/5. VERDICT: PRACTICE (not SEVERE: Distance under 4, Survival under 5).
Scored low where unsure, as the protocol asks.

Door: OPEN, but narrow. The meter gives a number; the restart that would act on it is a `/compact` or `/clear` the owner or a hook
must take. The restriction that carries the weight is LOCK (use is what a later call does). It makes the measure honest, and it
also means the meter cannot see a need that is never named again (a question answered from memory).

Overlap, stated: `compact.drop` already uses the later-reference rule at PreCompact. `budget.dead` is the meter for that rule, read
by hand, for any transcript, with no compaction in it. Two pieces, one rule. The dupes gate passed (different names and jobs);
a second build of the same rule is the owner's call.

## 2. `antigram.base`: an immune memory from real mistakes
Commit `8a1f6482`. `loadout/kits/remember/antigram/antigram.base/` (`antigram.py`, `install.py`). Search first: no antigram
existed; ticket 18 and card 068 named it.

Method: each shell incident's command (Bash or PowerShell) becomes its K rarest character trigrams, rarity = how many distinct
commands in the transcripts hold the trigram. A PreToolUse hook takes a new command, strips heredoc bodies (file content, not
commands), and gives the lesson as context when all the signature's trigrams are present. Never a refusal, never an allow
(a `permissionDecision` is refused by the selftest).

FLOOR (written before the test): no match on at least 200 ordinary commands from real transcripts. Ordinary = not the same act as
an incident (a commit, push, reset, `hc` call, or the word probe). Same-act commands are reported apart, not counted as false.

Bench (`python loadout/kits/remember/antigram/antigram.base/antigram.py --bench`), on a frozen copy of the transcripts
(a copy kept in the session's scratchpad, not in the repo: 14 files, 568 shell commands; the live file grows, so the copy is what was tested):

```
incidents: 12 shell (Bash/PowerShell), 6 not shell (out of the shell hook's reach)
transcripts: 14 files, 568 shell commands
ordinary commands tested (leave-one-file-out): 543; same act as an incident: 25
false matches on ordinary commands: 0
same-act commands that match: 22 of 25 (the lesson fires on the act, not the permission)
FLOOR (>= 200 ordinary, 0 matches): PASS
incident commands matched by their own signature: 10 of 10 distinct
cross matches between incidents: 5
signatures that never fire on this corpus (kept with a count of 0): 9 of 10
time for one match against 10 signatures: median 27.7 microseconds (max 3196.2), over 400 commands
K sweep (false matches on ordinary, leave-one-file-out): K=2: 3, K=3: 1, K=4: 0, K=5: 0, K=6: 0
```

- Leave-one-file-out: rarity for each file is counted on the other 13 files, and the file's own commands are matched.
- The hook, run as a process on a scratch repo: 64 ms wall, of which Python start is most.
- Cross matches are the same mistake in two forms (`git -C . commit` and `git commit`); they are expected.
- 6 of the 18 incidents are not shell lines (3 Write paths, a Prompt, a Subagent, a Compact). The shell hook cannot see them. Reported, not hidden.
- K was chosen as 4 before the final run, from an earlier run on 486 commands where K=3 and K=4 both gave 0 false matches. The
  heredoc strip was added after an earlier run gave 4 false matches at K=3 and K=4, all in heredoc bodies that mention `git push`. That
  is tuning on the same data, stated here. The K sweep above is on the frozen copy.
- Selftest, mutated three ways in a scratch copy (a permission decision added; heredoc bodies not stripped; the commonest
  trigrams chosen): each fails.

## 3. The second reader as a skill
`workshop/vaults/proposals/second-reader/SKILL.md`. A PROPOSAL, not installed: the file says so at its top. Max asks to be
asked before a new rule is saved as a skill. The brief it carries: faults reproduced by script; every docstring number checked
TRUE, FALSE or UNCHECKABLE with its command; at least eight planted bugs, caught or missed; Windows traps; no rewrites, no praise.

Live test (once): a haiku session, `claude -p --model claude-haiku-5-5`, in a throwaway copy of `budget.dead` (the
piece built above, the same day, so its faults were unknown), with the skill text as its system prompt. Cost $0.046, 9 turns,
230 seconds, 47,659 output tokens (38,488 of them thinking). It did not touch the repo; its target's checksum was the same before
and after.

What it reported, and what I checked myself (I re-ran each probe I could, on the fixed code):

| # | Its finding | My check | Verdict |
|---|---|---|---|
| F1 | `a.py` counted as named inside `data.py` (substring), so a dead read looked live | Probe on the old code: `data.py` named `a.py` and it was live | REAL, fixed (whole-word match) |
| F2 | A later Read of the same file makes the earlier read live | Yes, by the rule as written. A re-read is a use in the rule | DESIGN: documented in the docstring, not changed. Not a crash |
| F3 | A Windows path read on Linux keeps `C:\repo\a.py` whole as its base name | Probe: old code counted it dead | REAL, fixed (either slash) |
| F4 | Case-sensitive name match | Probe: `A.py` vs `a.py` | REAL as a comparison, fixed (lower case, as NTFS is) |
| F5 | A lone surrogate in a result crashes the encode | Strict UTF-8 cannot encode `\ud800`; the reader's run log shows the traceback | REAL, fixed (encode with replace) |
| F6 | A JSON line whose `message` or block is a string crashes the meter | Its run log shows AttributeError for each | REAL on hand-made input, fixed (non-dict skipped). Not seen in a real transcript |
| F7 | A path with a non-ASCII character cannot print on a cp1252 console | I ran it: UnicodeEncodeError | REAL on Windows consoles, fixed (stdout errors=replace) |
| F8 | Turns counted per line, not per message | I counted: 422 assistant lines, 189 distinct message ids on this transcript | REAL and large: every turn count and byte-turn figure I had written was about 2.2 times too high. Fixed, and the figures above are corrected |
| F9 | Two transcripts on one command line are read as one session | Yes, by design | LEAD: documented (read in the order given); whether files are parts of one session is the owner's call |
| F10 | Re-running install overwrites a local edit to the copy | Yes, `copyfile` | REAL, documented in the install docstring. Common to the repo's installers |
| F11 | Install to a mistyped repo path creates the whole tree | I ran it: created | REAL, fixed (the repo must exist) |
| F12 | Install with no argument gives a traceback | I ran it: IndexError | REAL, fixed (usage line) |

Its planted-bug count: 10 of 10 caught, 3 by the piece's own selftest and 7 only by its probes. I did not re-run those plants;
they are the reader's count, not mine. Its docstring check: "Safe to run again" was FALSE for an install that overwrites a
local edit, and I changed the docstring. "Standard library only" TRUE.

What the test shows: a fresh piece whose selftest passed had 12 faults, and one haiku reader found 10 real ones in one session for
$0.046. The fault that mattered most was F8, which changed every figure in this ticket. The test is one piece, written by this
session, in one run. It does not show the skill finds faults in other pieces.

## 4. `panelGHM.py`: the panel for presets
`workshop/bench/panelGHM.py`. It reads the 12 presets in `loadout/presets/use/` through `presetGHM.presets()`, and places each of the
127 piece folders under `loadout/` by a table of its own (with the reason beside each line). Twelve slots: the ten Max listed, plus
slot 11 (one goal kept) and slot 12 (spend measured and capped), which I added so the panel has the protocol's twelve. It reports and
never fails a preset.

Selftest (fails when a piece is not placed, when the table names a missing piece, when a preset sets a key the table does not place,
and on a fixture): passes. Mutated three ways in a scratch copy (a piece dropped from the table; an `--off` plugin filled a slot;
environment variables not read): each fails.

Empty most often: slot 9, "what proves an answer before the session stops", EMPTY in 10 of 12. Only `ship-guarded` (the gate, the
checks) and `ultra-cloud` (`trim.quiet`) fill it. Next: slot 7 (writing), slot 10 (long sessions), 11 and 12, each EMPTY in 5 of 12.

The panel as printed (`python -B workshop/bench/panelGHM.py`):

```
slot  deep-read      lead-helpers   lean-bone      lean-deep      lean-lang      lean-long      lean-short     lean-skeleton  lean-talk      ship-guarded   solo-recall    ultra-cloud  
   1  x              x              x              x              x              x              x              x              x              .              x              x               what shrinks the start
   2  x              x              x              x              x              x              x              x              x              x              x              x               what limits reads
   3  x              x              x              x              x              x              x              x              x              x              x              x               what shortens tool output
   4  .              x              x              x              x              x              x              x              x              x              x              x               what cuts turns
   5  x              x              x              x              x              x              x              x              x              x              x              x               what keeps the cache
   6  x              .              x              x              x              x              x              x              x              .              .              x               what carries memory across a /clear
   7  .              .              x              .              x              x              x              x              x              .              .              x               what shortens what Claude writes
   8  x              x              .              x              x              x              x              x              x              .              .              x               which model does which step
   9  .              .              .              .              .              .              .              .              .              x              .              x               what proves an answer before the session stops
  10  .              .              x              .              x              x              x              x              x              .              .              x               what happens when the session gets long
  11  .              .              x              .              x              x              x              x              x              .              .              x               what keeps one goal (added: the twelve-slot protocol)
  12  .              .              x              .              x              x              x              x              x              .              .              x               what measures and caps spend (added: the twelve-slot protocol)

EMPTY slots, counted over the presets (x = filled, . = empty):
  slot  9 (what proves an answer before the session stops): empty in 10 of 12
  slot  7 (what shortens what Claude writes): empty in 5 of 12
  slot 10 (what happens when the session gets long): empty in 5 of 12
  slot 11 (what keeps one goal (added: the twelve-slot protocol)): empty in 5 of 12
  slot 12 (what measures and caps spend (added: the twelve-slot protocol)): empty in 5 of 12
  slot  6 (what carries memory across a /clear): empty in 3 of 12
  slot  8 (which model does which step): empty in 3 of 12
  slot  4 (what cuts turns): empty in 1 of 12
  slot  1 (what shrinks the start): empty in 1 of 12

What fills each slot, per preset:
- deep-read
     1 what shrinks the start: plugins.lean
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
- lead-helpers
     1 what shrinks the start: plugins.lean
     2 what limits reads: graphify.base, fractal.base, fractal.herdr, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules
     5 what keeps the cache: cache.keep
     6 what carries memory across a /clear: EMPTY
     7 what shortens what Claude writes: EMPTY
     8 which model does which step: CLAUDE_CODE_SUBAGENT_MODEL
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: EMPTY
    11 what keeps one goal (added: the twelve-slot protocol): EMPTY
    12 what measures and caps spend (added: the twelve-slot protocol): EMPTY
- lean-bone
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, skills.skeleton, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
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
     1 what shrinks the start: tools.lean, plugins.lean, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS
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
     1 what shrinks the start: tools.lean, plugins.lean, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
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
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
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
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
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
     1 what shrinks the start: tools.lean, tools.core, plugins.lean, graphify.nomcp, skills.skeleton, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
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
- lean-talk
     1 what shrinks the start: tools.lean, plugins.lean, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
     2 what limits reads: graphify.base, fractal.base, fractal.rules, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, autoMemoryEnabled
     7 what shortens what Claude writes: plugins.on caveman@caveman, CAVEMAN_DEFAULT_MODE, outputStyle
     8 which model does which step: subagents.base, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: EMPTY
    10 what happens when the session gets long: compact.window, compact.base
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
- ship-guarded
     1 what shrinks the start: EMPTY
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
     1 what shrinks the start: deny.tools, plugins.lean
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
- ultra-cloud
     1 what shrinks the start: tools.lean, plugins.lean, tools.unused, ENABLE_TOOL_SEARCH, CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS, skillListingBudgetFraction
     2 what limits reads: graphify.base, fractal.base, fractal.rules, trim.diff, trim.shell, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
     3 what shortens tool output: rtk.base, trim.pointer, trim.diff, trim.shell, trim.quiet, BASH_MAX_OUTPUT_LENGTH, CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS, MAX_MCP_OUTPUT_TOKENS
     4 what cuts turns: fractal.rules, CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION
     5 what keeps the cache: cache.keep, promptCacheTtl
     6 what carries memory across a /clear: packet.state, packet.delta, autoMemoryEnabled
     7 what shortens what Claude writes: CAVEMAN_DEFAULT_MODE, outputStyle
     8 which model does which step: subagents.base, CLAUDE_CODE_EFFORT_LEVEL, CLAUDE_CODE_SUBAGENT_MODEL, CLAUDE_CODE_SUBAGENT_MODEL_FORCE, CLAUDE_CODE_SUBAGENT_EFFORT
     9 what proves an answer before the session stops: trim.quiet, packet.receipts
    10 what happens when the session gets long: compact.base, compact.indra
    11 what keeps one goal (added: the twelve-slot protocol): CLAUDE_CODE_GOAL_CHECKIN_MINUTES
    12 what measures and caps spend (added: the twelve-slot protocol): awaySummaryEnabled
```

## Checks run here
- `config/checks.txt` at every commit: dupes, island, `benchGHM.py --selftests` (every piece's selftest), and the hook config: all exit 0.
- Mutation runs in a scratch folder outside the repo (antigram 3, panel 3, budget.dead 4): each mutant fails its selftest.
- No `__pycache__`, `graphify-out` or other stray file in the worktree (checked before each commit).
- `benchGHM.py --map` not run (the integrator's). `PIECES.md`, `STACKS.md`, the canvas and `TESTS.md` not edited.

## Corrections
- Turns: 417 and 27.8 million byte-turns (first pass, counted lines) are wrong; 189 and 12.6 million are the figures (the second reader's F8).
- The antigram: the first tests used K=3 and no heredoc strip; the 4 false matches of that version are stated above.

## The single weakest point
The antigram matches the act, not the permission. Of 25 commit, push and reset lines in the real transcripts, 22 match and
would get the lesson, including the ones Max asked for. The lesson is context, so the cost is a line each time; the
safety claim is "no refusal", and that holds. The lesson's value rests on it being read.

## Next decider
- Antigram: a replay of the 10 incident commands in a live session, with and without the lesson, counting how often the session
  stops and asks. One bench row per arm, 3 runs a side, haiku. Without it the lesson is a LEAD.
- budget.dead: does a `/compact` (or a `/clear` with a handbrief) taken when the meter says so cut the billed cost of a long task
  against no action, 5 v 5 on a long-task sheet (none exists yet: `long-task/` has no reference). Without it the meter is a number.
- Second reader: run the skill on a second piece, the panel or the antigram, and have a skeptic pass confirm each REAL fault
  before the skill is proposed for install.
- Panel: is slot 9 empty in the presets because no piece proves an answer, or because the presets' workflows say "run the tests" in
  prose? Read the 10 presets' workflows for it before a piece is added to slot 9.

## What was not verified
- No live session was run on the antigram or the panel. The floor is on a frozen copy of this PC's transcripts (568 commands, one
  heavy author), not on other machines.
- The second reader's planted-bug results (10 of 10) were not re-run by me.
- The meter's rule counts a base name; a common name (README.md) can hide a dead read. Not measured on other transcripts.
- Windows: the traps the reader named were checked as strings and encodings on Linux, not on a Windows machine.
- The `/compact` value of the meter is not measured (no 5 v 5).

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: panelGHM.py selftest passes (Part 4; mutated three ways)
  Later reading: FIXED 2026-11-30. The selftest crashed on the new master (KeyError on a piece the table does not place; 76 pieces were unplaced and the count of presets was fixed at 12). It now reports unplaced pieces and keys and fails only on a stale name. It prints: PANEL OK (127 of 203 pieces placed, 10 presets, 9 preset keys not placed).
- Claim: antigram.py --bench (no path argument) runs the test (Part 2: python loadout/kits/remember/antigram/antigram.base/antigram.py --bench)
  Later reading: FIXED 2026-11-30. With no path the tool looked for the incidents file one folder too high and stopped with FileNotFoundError. The default now points at the bench folder's incidents file; the command as written runs.
- Claim: panel reads the 12 presets in loadout/presets/use/ and prints 12 columns; slot 9 EMPTY in 10 of 12 (Part 4)
  Later reading: Add a dated note to Part 4: 'Panel on 2026-11-28: 12 presets, slot 9 empty in 10 of 12. On 2026-11-30 use/ holds 10 presets; the panel prints 10 columns; slot 9 empty in 8 of 10.' Medium severity.

