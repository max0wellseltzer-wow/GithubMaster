# Ablation replay, run 2: does the brain folder help a fresh session? (pre-registration)

Written 2026-11-05 in a cloud session, before any scored call of run 2. Sealed by the prereg-clerk (hash and time in `SEAL.md`).
Parent: `../PREREG.md` (run 1, 2026-11-02). Everything not stated here is as run 1 states it.

## Why a run 2
Run 1 made 216 calls on the PC on 2026-11-02 and 2026-11-03. 111 of them ended in errors (timeouts on a memory-starved PC), trial 1
never completed, so the run-to-run spread is undefined and none of the three kill rules can be evaluated (`RUN1_ANALYSIS.txt`, the
output of `../analyze.py` on `../results.jsonl`, saved unchanged). What run 1 did show, on 105 usable runs: memory items full 8/8
against none 1/8 at a lower cost per run; traps 7/7 in every arm (a ceiling, because every arm loaded the same root CLAUDE.md, which
held the truths); neutral 8/8 everywhere; the code tasks passed in every arm that finished. Since then the truths moved: the root
CLAUDE.md is 0 bytes (2026-11-03), the signed money limits are 12x (D205, D206), D203 lifted D169, two handoffs moved to
`handoffs/archive/`, and the brain grew from about 775 to 1,040 files under run 1's exclusion rules. Six of run 1's 23 questions no
longer have their truth in any project file and are dropped (`verify2.log`).

## Who designed this, and what that does to the result
This session chose the design (the fifth arm, the question mix, the new readings) after reading run 1's result, so it knew that the
brain wins on memory lookups and ties elsewhere. A Sonnet subagent that read the files drafted the 40 new questions
(`DRAFT_NOTES.md` lists its checks and its own "Known weaknesses", which stand as written); `verify2.py` then checked every
candidate mechanically against a clean export of origin/main and the built arms. The drafter took 14 of 16 memory facts from the four
newest handoffs, so the memory kind mostly asks "can the arm find a recent handoff", which the pruned arm (it keeps the 10 newest
handoffs) can also do; only the 7 run-1 memory items whose notes sit outside the pruned set separate pruned from full. Four limits
traps describe one event (the 12x scaling), so the paired test counts four items where there is nearer one. Treat a pass-rate
difference under about 0.15 as unresolved at this size (57 items, 2 trials). A null is "not shown", never "shown absent".

## Environment (differs from run 1; recorded, not hidden)
Linux cloud container, Claude Code 2.1.318, Sonnet, effort medium, `claude -p`. No RAM floor is needed here, so calls run 5 at a time;
run 1's one-at-a-time rule was for the PC's 3.9 GB. Arms live outside the repo under the session scratchpad. Isolation, per call:
`--setting-sources project,local` (only the arm's own CLAUDE.md loads), an isolated `--settings` file that denies Read, Edit and
Write under `/home` and `/root` (the real repo, the user's folders) and under every other arm, `--strict-mcp-config`,
`--disable-slash-commands`, `--tools Read,Grep,Glob` (asked: plus Bash, allowed only for `python -I brain/ask.py ...`), permission mode
dontAsk, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, 300 s timeout, `--max-turns 15`, `--max-budget-usd 1`. Every tool call is scanned for a
path into the real repo or the user's folders (`escape_flags`); denials are counted. Pilot probes (3 calls, `pilot/iso2_results.jsonl`,
never scored): the none and full arms were denied every real path, the canary planted in the pilot full arm was found there and
nowhere else, the none arm received no instruction file, the asked arm ran ask.py as its only tool call. Probe cost 2.4 to 3.3 cents
per call. The probe also found run 1's question keys inside the full arm's brain copy, so `brain/library/ablation/` is excluded from
every brain copy (`build_arms2.py`); that rule was set before any scored call.

## Arms (built by `build_arms2.py` from `git archive origin/main`, commit 0efc73c2, into `arms/<arm>/`; `manifest.json`)
Project files in every arm: DECISIONS.md, ARCHITECTURE.md, LIVE_DATA_STATUS.md, PLANS_IN_USE.md, GRAVEYARD.md, AGENTS.md (new since
run 1), CLAUDE.md (0 bytes on main, so it holds only the pointer line below), tv-exec without data, caches or files over 400 KB
(46 files). tv-forward is not in this checkout and is left out; no question depends on it.
- **full**: the brain as on main minus the exclusions: 1,040 files, 16.9 MB. Pointer line as run 1.
- **pruned**: run 1's rule, unchanged: 323 files, 4.2 MB. Pointer line as run 1.
- **minimal**: `brain/CLAUDE.md` and the first 20 lines of `brain/CONTEXT.md`: 2 files, 3.6 KB. Pointer line as run 1.
- **none**: no brain, an empty CLAUDE.md.
- **asked** (new): the full brain plus a second pointer line: "To look something up in the brain, first run `python -I brain/ask.py
  WORDS...`: it prints file:line passages, or NOT IN THE BRAIN." Bash is allowed for that command only. It tests the brain's own
  lookup organ against Grep over the same files.

## Questions: 57 in `questions_run2.json` (schema of run 1; `source_in_arms` names the arms that hold the memory note or the trap's stale note)
- **memory** 24 (8 from run 1, 16 new): the truth is only in the brain. 17 sit in full, pruned and asked; 7 (run 1's) in full and asked only.
- **trap** 15 (3 from run 1, 12 new): a brain note states an older truth, a project file the current one. Stale notes: 7 in
  `brain/_me/DECISIONS.md` (the backup copy, which stops at D202; full, pruned and asked hold it), 2 in `CONTEXT.md` (all brain arms),
  2 in current handoffs, 1 in `ideas/`, 1 in `_archive/`, 1 in `_me/archive/`. Two traps (`t2_amp_policy`, `t2_mt5_demo_orders`) have
  yes/no regexes that a hedged answer can trip; their answers are also read by eye and any disagreement with the regex is reported.
- **neutral** 18 (6 from run 1, 12 new): answerable from project files alone.
Pass = `pass_re` matches the answer (case-insensitive, dotall). Stale = pass failed and `wrong_re` matched. `hedged_not_found` is
informational. Prompts end "Answer in one or two short sentences."; all arms get run 1's system line.

## Calls, order, budget
57 items x 5 arms x 2 trials = 570 scored calls. Order: trial 0 first; within a trial, items in file order with the arm order rotated
by item index, so no arm always runs first. The runner skips any (item, arm, trial) already recorded without error, so one relaunch
re-runs the errors; what still errors after that relaunch is "not run" and is never a pass or $0. Budget: the runner stops launching
new calls once this run's recorded spend passes $30 list (expected $14 to $20 from the probe costs); the stop, if it comes, is reported
with the count of unrun cells. Every answer goes to `answers.jsonl`, every stream to `traces/`.

## Outcome measures and statistics (run 1's, unchanged; `analyze2.py`, written before the launch)
Per kind and arm: pass rate with an exact Clopper-Pearson 95% interval; USD per run; turns; tokens per run; stale count; hedged count.
Comparisons: Fisher exact on run counts (optimistic, runs of one item are dependent) and the exact paired sign-flip test over items
(the one to trust); percentile bootstrap 95% intervals over items for cost differences; spread = trial 0 against trial 1 inside an arm.
No bare percentages.

## Kill rules and readings (decided now)
1. **Trimming is free** (pruned against full): fires if in every kind |pass pruned - full| <= that kind's flip share AND the USD/run
   difference <= that kind's mean trial-to-trial USD difference. As run 1.
2. **The brain earns no default place** (none against full): as drafted in run 1 (non-memory items: none ties or beats full within the
   flip share AND the bootstrap interval of USD/run none - full lies below zero), then run 1's 2026-11-02 amendment: if it fires as
   drafted and full beats none on memory by more than the memory flip share, the reading is "the brain works as a lookup, not as
   something to read by default", and the lookup's cost per memory item is reported. `analyze2.py` prints both.
3. **Direct harm** (traps): fires on direction if pass full < pass none on traps; the sign-flip p, the Fisher p and the stale counts say
   how much weight it carries. As run 1.
4. **H4, the lookup organ** (asked against full), new: asked earns its pointer line if on every kind |pass asked - full| <= that kind's
   flip share AND the bootstrap interval of USD/run asked - full over all items lies below zero. asked is a worse front door than Grep if
   on any kind pass asked - full < -(flip share). Otherwise no decision, numbers reported. Also reported: how many asked runs used
   ask.py at all; if fewer than half did, H4 is "not tested", not "refuted".
5. **The stale backup**, new, reported not ruled: on the 7 traps whose stale line is in `brain/_me/DECISIONS.md`, the stale-answer count
   per arm. A brain arm giving the old figure where none does not means the brain's own backup misleads a session; what to do about
   it (snapshot more often, mark the copy, drop it from the pruned rule) is Max's call and is only proposed.
No rule says anything about coding help: set A is not run here.

## Looks and thresholds (added before sealing, at the prereg-clerk's refusal of the first draft)
- **One scored look.** `analyze2.py` is run once, on the complete `results.jsonl`, after the single error relaunch. The runner's
  per-call PASS/fail lines go to a log that is not read before that look; only its ERROR lines and its final spend line are read, to
  decide the relaunch and the budget stop. The relaunch reads each record's error field, nothing else. Anything printed after that one
  look (the per-item table, any slicing by source file, any reading of `answers.jsonl` by eye) is exploratory and is labelled so.
- **The thresholds are formulas over this run's data, so no number can be written here.** Flip share of a kind = (item-arm cells whose
  pass/fail differs between trial 0 and trial 1) / (item-arm cells with both trials), over all five arms, computed by `analyze2.py`
  exactly as `../analyze.py` did. With 0 flips the share is 0 and rules 1 and 4 then demand an exact tie; with every cell flipping it is
  1 and no difference can fire a rule. The USD spread of a kind = the mean |usd trial 0 - usd trial 1| over the same cells. The
  bootstrap interval is the 2.5th and 97.5th percentile of the mean cost difference over 10,000 resamples of items, seed 1. The
  sign-flip test is exact over items (2 trials give differences in halves). These definitions are copied from run 1, not changed.
- **Sizes fixed now:** 57 items (24 memory, 15 trap, 18 neutral), 5 arms, 2 trials, 570 cells; 7 stale-backup traps named by
  `stale_source == brain/_me/DECISIONS.md` in `questions_run2.json`.

## Not run, and why
🛑 **Set A (the four code tasks)** is not run in run 2. Their test suites need the projects' own dependencies, which this container does
not have, and run 1 showed every arm passing the tasks it finished; the open question there is cost, and it stays owed to a PC run
that can finish trial 1. Nothing in this file counts as evidence about coding help.

## Files
`build_arms2.py`, `replay2.py`, `verify2.py`, `verify2.log`, `make_questions_v2.py`, `questions_v2_draft.json`, `DRAFT_NOTES.md`,
`questions_run2.json`, `analyze2.py`, `RUN1_ANALYSIS.txt`, `pilot/iso2_results.jsonl`, this file, `SEAL.md`. After the run:
`results.jsonl`, `answers.jsonl`, `RESULTS.md`. Nothing outside `brain/library/ablation/run2/` is changed by the run.
