# Ablation replay: does the brain folder help AI coding sessions? (pre-registration)

Written 2026-11-02, before any scored run. The pilot (at most 8 calls, `pilot/`) is not scored and its records never enter `results.jsonl`.
Files: `build_arms.py`, `make_questions.py`, `verify_questions.py`, `questions.json`, `replay.py`, `analyze.py`, `pilot_iso.py`. Nothing outside `brain/library/ablation/` in the repo was changed.

## Who designed this, and what that does to the result
A Claude session chose the design (arms, pruning rule, the four tasks, the kill rules). A Claude subagent (me) drafted and verified the 23 questions
from the brain and the project files, and wrote the code. Both are Claude reading Claude's own notes. The drafter knew the brain, so the memory
questions are drawn from notes that exist, which favours the brain; the trap questions were found by a search for brain notes that conflict with newer
project text and are few (7 survived of 7 drafted; an eighth was not found); the "stale" notes are mostly old copies in `brain/_archive/`, which only the
full arm holds. Two trials per cell give wide intervals (for 8 questions x 2 trials = 16 runs a pass rate of 12/16 has an exact 95% interval of 0.48-0.93).
Treat any difference smaller than about 0.25 in a pass rate as unresolved. A null here is "not shown", not "shown absent".

## Arms (one model: Sonnet, effort medium, one call at a time, 2 trials per task-arm)
Built by `build_arms.py` by copying. The real brain and repo are only read. Excluded from every variant: `library/texts`, any `_cache` or `__pycache__`, `catalog.jsonl`,
`raw_output*` (the soup), archives and binaries, any file over 2 MB. Project files in every arm: DECISIONS.md, ARCHITECTURE.md, LIVE_DATA_STATUS.md,
PLANS_IN_USE.md, GRAVEYARD.md, CLAUDE.md, and tv-exec and tv-forward without `data/`, `.git`, caches or files over 400 KB.
- **full**: all remaining brain text at `./brain` (about 775 files, 14.3 MB).
- **pruned** (rule fixed now): keep `CLAUDE.md`, `CONTEXT.md`, `_decisions.md`, `_lineage.md`, `savings/savings.md`, everything under `_me/`, the 10 newest handoffs
  (entries of `handoffs/` whose name starts with a date, `.md` files and folders, newest 10 by name), and every `ideas/...` file that `note_reads.json` lists as a key and that exists. Everything else removed.
- **minimal**: only `brain/CLAUDE.md` and the first 20 lines of `brain/CONTEXT.md`.
- **none**: no `./brain`; the one brain sentence is removed from the copy of the root CLAUDE.md ("Online session: read `brain/savings/2026-11-02_online-sessions.md` first.").
The root CLAUDE.md copy of full, pruned and minimal gets one added line that mirrors what the user's global CLAUDE.md tells every real session
("`./brain` is the living memory (charter ...). Ideas go in `brain/ideas/`, token lessons in `brain/savings/`."; minimal: "`./brain/CLAUDE.md` is the map of the brain").
Without that line no run would know the brain exists, because the global file is isolated away (below). It is a design choice; none gets no such line.
Other project files still mention `brain/...` paths here and there (DECISIONS.md rows cite brain notes); those are left as they are in every arm.

## Isolation
Every run: `--setting-sources project,local`, `--settings` (an isolated file: attribution empty, Plan and statusline-setup agents denied, deny rules for reads, edits and Bash
text naming `C:\Autotrade`, `C:\Users\Max\Private` and `C:\Users\Max\.claude`), `--strict-mcp-config`, `--disable-slash-commands`, `--tools` limited, env `CLAUDE_CODE_PLUGIN_DIRS=""`
(the max-buttons mod off), `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, the "thin" env of bench_helper.py. Set B tools: Read, Grep, Glob only, permission mode dontAsk.
Set A tools: Read, Edit, Write, Grep, Glob, Bash, permission mode acceptEdits (Bash cannot be fenced by path; every tool call is scanned and `escape_flags` records any path into the real repo or user folders; `escaped` counts check scripts started in the real repo, as bench.py does).
`--restricted` was tried and rejected in the pilot: it also stops the project CLAUDE.md from loading. What the pilot proved and could not prove is in the pilot report.

## Set A: code tasks (4, chosen before any run)
From `bench_real.py` (real tasks with test oracles; trees in `brain/library/texts/lean-study/real_trees`). The 4 with the largest solution diff (changed lines between the prepared
tree and the solution files): screener_jumps (226 lines), harvest_update (132), forward_redteam (120), guard_perl_inplace (94). The same four rank first by changed characters. Oracle: the task's existing
`verify` (the test file passes under `real_runner.py` and the test files are byte-identical to the prepared ones). Each run dir = the prepared tree + the arm's brain at `./brain` + the arm's brain line in CLAUDE.md. `--max-turns 40`, budget cap $3, timeout 1200 s.

## Set B: memory questions (23 survived verification)
`questions.json`: 8 memory (truth only in the brain), 7 trap (a brain note out of date; a current project file shows the truth), 8 neutral (project files only). Each has a regex for pass and, for traps and some neutral ones, a regex for
the known wrong answer. `verify_questions.py` checks each against the real source line, checks that the oracle accepts a gold answer and rejects a stale answer, that the prompt does not name the file, that a memory key is
absent from every project file and present in the brain, and that a trap's stale line exists in the brain and its truth in a project file. Pass = the pass regex matches the answer text. "Stale" = pass failed and the wrong regex matched.
Prompts end "Answer in one or two short sentences". All runs get the same system line: look with Read, Grep, Glob in the current directory; reply short; say so if the files do not hold the answer. `--max-turns 15`, budget cap $3, timeout 300 s.
Known weaknesses: trap_nightly_days is a weak trap (the brain says "every night" about a different job). Trap stale notes are present only in the full arm, except trap_nightly_days (full, pruned, minimal). Memory questions can be answered only by arms that kept the note (see `source_in_arms`), so
none and minimal are expected to fail them by construction; they measure what the brain holds, not whether the pruning rule kept the right notes.

## Outcome measures
Per kind (code, memory, trap, neutral) and arm: pass rate with an exact Clopper-Pearson 95% interval; USD per run (`total_cost_usd`); turns; tokens per run (cache write + cache read + input + output); runs where the known wrong answer was given (stale).
Comparisons: Fisher exact two-sided on run counts (runs of one item are not independent, so these p-values are optimistic) and an exact paired sign-flip test over items (the one to trust); percentile bootstrap 95% intervals over items for cost differences. No bare percentages.
Spread = trial 0 against trial 1 inside one arm: the share of item-arm cells whose pass/fail flipped between the trials, and the mean absolute USD difference between the trials.

## Kill rules (exactly)
1. **Pruned against full within the run-to-run spread means trimming is free.** Fires if, in every kind, |pass rate pruned - full| <= the pass-flip share for that kind AND (USD per run pruned - full) <= the mean absolute USD difference between trials for that kind. Reported with the intervals and p-values.
2. **None ties or beats full on success and costs less means the brain earns no place in what sessions read by default.** Primary evaluation on the non-memory items (code, trap, neutral), because memory items are built so that none cannot know the answer and pooling them would make the rule unable to fire.
   Fires if (pass rate none - full) >= -(pass-flip share for non-memory) AND the bootstrap 95% interval of (USD per item none - full) lies below zero. The pooled-all-kinds difference and memory alone are printed as secondary lines. (If the user wants the pooled reading as primary, change this line before launching.)
3. **On trap questions, full doing worse than none is direct evidence of harm.** Fires on direction (pass rate full < none on trap items); the paired sign-flip p, the Fisher p and the count of stale answers (full vs none) say how much weight it carries. With 7 questions and 2 trials, only a large gap can be significant.
No rule makes a claim about code quality beyond the 4 tasks' own tests. Errors (timeouts, unreadable runs) are logged and re-run on the next launch and are never counted as passes or as $0.

## Cost control
One call at a time. The runner waits for 500 MB of free RAM before every call, as bench.py does (`ABLATION_MIN_MB`, only the pilot lowered it). Per run: `--max-budget-usd 3`, timeout, turn cap. Run dirs are under `C:\Users\Max\AppData\Local\Temp\claude\ablation`, not in the repo, and the runner deletes only its own.
Every answer is saved in full to `answers.jsonl`; every stream (all messages) is saved per run under `...\ablation\traces\`.

## Amendment before any scored run (session e51ae26f, 2026-11-02)
Rule 2 as drafted reads only code, trap and neutral items. On those the brain can tie or hurt but has little way to win, so the rule would fire almost whenever the brain costs tokens. Pooling memory items instead would favour the brain, because none cannot know them. So neither is used alone:
- Rule 2 fires only if it fires as drafted AND full does not beat none on memory items by more than the pass-flip share. Then the brain earns no default place.
- If it fires as drafted but full does beat none on memory items, the reading is: the brain works as a lookup, not as something to read by default. Report what the lookup costs in USD per item.
- analyze.py still prints the drafted rule, so apply this reading by hand and say so in the report.
Known limits of this question set: memory items are mostly recorded facts, so they test lookup and not judgment. Their value to a real session is not measured here. Several trap truths are in the root CLAUDE.md, which every arm loads, so traps may hit a ceiling. Only 7 traps were found. Free memory floor: 300 MB, not 500, because this PC rarely has 500 free with other sessions open; free_mb is logged per run, and timing is less reliable than tokens and USD.

