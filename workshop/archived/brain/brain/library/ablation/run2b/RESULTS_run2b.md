# Ablation replay, run 2b: results on the siblings' question bank (2026-11-05)

Pre-registered in `PREREG_run2b.md`, sealed by the prereg-clerk at 15:17:14 UTC (`SEAL.md`; the plan's header says "15:20 UTC", a time
written before the clock was read, and the seal notes it; the hash binds, not the header). The 170 scored calls ran from 15:17 to 15:28
UTC, five at a time; 170 of 170 cells completed, none errored, no relaunch; spend $6.91 of the $10 cap. `analysis.txt` is the output of
`../run2/analyze2.py --questions questions_run2b.json` on the complete `results.jsonl`, run once: the single look. Isolation held: 0 of
170 runs named a path into the real repo or the user's folders; 3 runs (asked arm) had a Bash command other than ask.py denied.

## In one paragraph
On 17 memory questions written by ten sibling sessions that never saw this design, the full brain passed 33 of 34, the brain with ask.py
as its front door 34 of 34, the pruned brain 18 of 34, the map alone 8 of 34, and no brain 0 of 34. The full brain also cost less per run
than no brain (3.7 against 5.5 cents). Run 2's lookup result replicates on an independent bank, and the refuters' worry that twelve of
the questions could be answered without the brain did not hold inside the arms: the no-brain arm passed none of them.

## Pass rate per arm (exact 95% Clopper-Pearson), cost and turns per run
| arm | pass | rate | 95% interval | usd/run | turns | hedged "could not find" |
|---|---|---|---|---|---|---|
| full | 33/34 | 0.97 | 0.85 to 1.00 | 0.037 | 4.1 | 2 |
| pruned | 18/34 | 0.53 | 0.35 to 0.70 | 0.053 | 7.7 | 17 |
| minimal | 8/34 | 0.24 | 0.11 to 0.41 | 0.037 | 8.1 | 26 |
| none | 0/34 | 0.00 | 0.00 to 0.10 | 0.055 | 6.4 | 34 |
| asked | 34/34 | 1.00 | 0.90 to 1.00 | 0.022 | 3.7 | 0 |

Run-to-run spread: pass flipped between trials in 0.01 of 85 item-arm cells; mean trial-to-trial cost difference $0.017.

## The readings, as pre-registered
- **R1, replication of the lookup result: REPLICATES.** pass(full) - pass(none) = +0.97 (33/34 against 0/34), paired-item sign-flip
  p < 0.001 (Fisher p < 0.001), above the 0.50 threshold; full cost less per run than none, -$0.018 (bootstrap 95% interval -0.033 to
  -0.003), so the cost condition holds too.
- **R2, the refuters' guessability flags: the flags did not hold.** The no-brain arm passed 0 of 24 runs on the twelve flagged items and
  0 of 10 on the five unflagged ones (exact 95% interval for 0 of 24: 0 to 0.14). The refuters had searched the whole repository, where the
  facts do sit in pasted copies of the brain's notes; the arms carry neither those copies nor the brain, and general knowledge gave the
  no-brain sessions nothing. R1 therefore stands on all 17 items; the secondary line on the five unflagged items is full 10/10, none 0/10.
- **R3, the pruned brain:** on the 9 items only the full brain holds, pruned passed 2 of 18 (both on `sib_ripe_seed_four_ways`, whose four
  words also appear in files the pruned arm keeps); on the 8 items pruned holds, 16 of 16. Its loss is exactly the notes run 1's rule
  drops, as in run 2. Pruned was also the second dearest arm (5.3 cents a run, 7.7 turns): a brain that lacks the note searches on.
- **R4, ask.py as the front door on brain facts:** asked 34/34 against full 33/34 and cheaper by $0.015 a run (interval -0.026 to -0.006);
  32 of 34 asked runs used ask.py. The plan's wording covered a tie and a loss, not a gain, so the pre-stated reading prints "no decision";
  read as written, asked did at least as well as full and cost less, which is what "earns the line for brain facts" asked for. Together with
  run 2 (where the same line cost 4 of 36 project-file facts), the honest statement is: the ask.py line helps for brain facts and hurts for
  project facts, so its wording, not its existence, is the open question.
- **The minimal arm:** of the 5 items whose note is `CONTEXT.md`, minimal passed 8 of 10; the miss (`sib_seal_sha256_witness`, 0 of 2) sits
  on line 22, past the 20 lines the minimal arm holds, which `source_in_arms` (a file-level check) did not see. On the other 12 items,
  minimal passed 0 of 24. The map tells a session the brain exists and gives it nothing to read.

## Deviations from the plan
None in design, arms, questions, scoring or analysis. The only text written after the look is this page; the minimal-arm line-22 remark
and the R4 wording remark are readings of the pre-registered output, labelled here.

## What this does not show
Seventeen lookups of recorded facts, all memory kind, by a fresh agent in one cloud environment, with questions that favour the newest and
most-cited notes (nine of seventeen come from CONTEXT.md, the lineage, ask.py and the reproduction note). No trap or neutral items, so
nothing here speaks to harm or to project-file facts; run 2 does. Two trials and 17 items: a pass-rate difference under about 0.2 is
unresolved. The senders knew the brain; what they did not know was the arms or the design.
