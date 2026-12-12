# Ablation replay, run 2b: the siblings' question bank (pre-registration)

Written 2026-11-05 at 15:20 UTC, before any scored call of run 2b. Parent: `../run2/PREREG_run2.md` (sealed 14:33 UTC, run complete at
15:00 UTC, `../run2/RESULTS.md`). Everything not stated here is as run 2 states it: the same five arms, the same isolation, the same
runner, scoring and statistics, one look.

## Why a run 2b
Run 2's weakness, stated in its plan: the memory questions were drafted by agents that knew the brain, 14 of the 16 new ones from the four
newest handoffs. At 14:07 UTC this session asked thirteen sibling sessions for exam questions; eleven answered between 14:49 and 14:54,
after run 2 was sealed. Their questions were written by sessions that never saw this design or its arms. Run 2b asks the same question
of the same brains with that independent bank: does the lookup result of run 2 (full brain 47 of 48, no brain 4 of 48 on memory items)
replicate when the questions are not this session's?

## The bank, and how its keys were made
`sibling_bank_raw.json`: the 20 questions as sent (after removing duplicates across senders, two facts that also sit in AGENTS.md, two
whose truth lives in folders the arms do not carry, and the ripe-seed question that six senders sent and one sender's own control run
showed a no-brain agent can guess). A workflow of four drafting agents (five questions each) read each source line, wrote the prompt
(no file, folder, "brain" or ruling id named), the pass regex, the key and the gold, and ran a grep for the key outside `brain/`; four
fresh refuting agents then tried to answer each prompt without the brain, tested each regex against the gold and three wrong answers,
and checked for leaks. `verify2b.py` then applied run 2's mechanical checks against the built arms (key on the stated line; regex
accepts gold; prompt names no source; key absent from arm none's project files and present in arm full's brain). Survivors: **17, all
memory kind**, in `questions_run2b.json`; `verify2b.log` says why 3 were dropped (one key sits in `tv-exec/tests/test_runner.py`, which
every arm carries; two prompts name their source).

The refuters flagged 12 of the 17 as "guessable without the brain", almost always because the fact also appears in files outside the
arms (verbatim pastes under `ALL_PLANS_2026-10-28/`, `living_prompts/`, commit-message dumps) or because a plausible guess exists. The
arms do not carry those folders, so the flags are kept as a label, not as a drop rule: the five unflagged items are
`sib_crossbreed_expemory`, `sib_ask_passage_width`, `sib_claude_md_emptied`, `sib_thinking_sig_chars`, `sib_soup_near_threshold`. The no-brain
arm's pass rate on the flagged twelve is the direct measure of whether the refuters were right.

Where the notes live (`source_in_arms`): 5 items in `CONTEXT.md` lines 5 to 22, which full, pruned, minimal and asked all hold; 3 items in
files full, pruned and asked hold; 9 items only full and asked hold. So minimal can answer at most 5, pruned at most 8, none none of them
except by guessing.

## Arms
Byte copies of run 2's arms (built from `git archive origin/main`, commit 0efc73c2, by `../run2/build_arms2.py`; `manifest.json` copied
beside this file). That export predates this folder, and `brain/library/ablation/` is excluded from every brain copy anyway, so neither
the bank nor its keys can be read by any arm. The pilot canary files are not in these arms.

## Calls, order, budget, looks
17 items x 5 arms x 2 trials = 170 scored calls with `../run2/replay2.py` (unchanged; `--questions questions_run2b.json`, `--out` the
run-2b folder outside the repo), five at a time, item order as in the file with the arm order rotated by item index. One relaunch for
errors, then "not run". Budget cap $10 list (run 2 cost 3.3 cents a call). **One scored look:** `../run2/analyze2.py --questions
questions_run2b.json` once on the complete `results.jsonl`; its per-item table is read in that look; anything after is exploratory and
labelled. Scoring as run 2 (pass regex, case-insensitive, dotall; no wrong regexes exist in this bank, so no stale counts).

## Readings, decided now (no new kill rules; run 2's rules 1 to 3 print but only the memory kind exists here)
- **R1, replication of the lookup result:** replicates if pass(full) - pass(none) on the 17 items is at least 0.50 with the paired
  sign-flip p below 0.05, and full costs no more per run than none (bootstrap interval of USD/run full - none not above zero). Fails to
  replicate if the difference is under 0.25. Between: unresolved at this size.
- **R2, the refuters' guessability flags:** reported as pass(none) on the 12 flagged items against the 5 unflagged, with exact intervals.
  If none passes more than half of the flagged items, the independent bank is partly answerable without the brain and R1 is read on the
  5 unflagged items as well (printed as a secondary line).
- **R3, the pruned brain:** pass(pruned) on the 9 items only full and asked hold is expected near 0; pass(pruned) on the other 8 is
  compared with full within the memory flip share. Reported, not ruled.
- **R4, ask.py as the front door on brain facts only:** asked against full on these 17 items, pass and USD/run, with run 2's H4 reading
  (tie within the flip share and cheaper with the interval below zero earns the line for brain facts; a loss beyond the flip share does
  not). This is the memory-only half of H4; run 2 already showed the cost on project-file facts.
- The minimal arm's 5 reachable items (CONTEXT.md) are reported as pass(minimal) on those 5 against the other 12.

## Who designed this, and what that does to the result
The senders knew the brain but not the arms or the question kinds; the drafters knew only the twenty questions and the files; this
session chose the readings after seeing run 2, so R1's threshold of 0.50 was chosen knowing run 2 gave 0.90. All items are lookups of
recorded facts, several of them numbers a session could reach by reading CONTEXT.md's first lines, so 2b tests the independence of the
question source, not a new kind of question. 17 items and 2 trials: a difference under about 0.2 in a pass rate is unresolved.

## Files
`sibling_bank_raw.json`, `questions_sib_draft.json` (the drafters' and refuters' fields per question), `verify2b.py`, `verify2b.log`,
`questions_run2b.json`, `manifest.json`, this file, `SEAL.md`; after the run: `results.jsonl`, `answers.jsonl`, `analysis.txt`,
`RESULTS_run2b.md`. Nothing outside `brain/library/ablation/run2b/` is changed by the run.
