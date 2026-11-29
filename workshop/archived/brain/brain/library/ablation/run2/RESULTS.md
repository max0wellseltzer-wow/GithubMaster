# Ablation replay, run 2: results (2026-11-05)

Pre-registered in `PREREG_run2.md` (sealed by the prereg-clerk at 14:33:24 UTC, `SEAL.md`). The 570 scored calls ran from 14:34 to 15:00 UTC,
five at a time; 570 of 570 cells completed, none errored, so the one allowed relaunch was not needed; spend $18.62 of the $30 cap.
`analysis.txt` is the output of `analyze2.py` on the complete `results.jsonl`, run once: that was the single look the plan allows, and the
per-item table in it was read in that same look. Isolation held: 0 of 570 runs named a path into the real repo or the user's folders;
18 runs (all in the asked arm) had a Bash command other than ask.py denied and fell back to Grep.

## In one paragraph
The brain works as a lookup, and a cheap one. On the 24 memory items (facts recorded only in the brain) the full brain passed 47 of 48,
no brain 4 of 48, and the full brain cost less per run than no brain (3.1 against 5.4 cents, 3.3 against 6.4 turns). Over all 114
runs per arm the brain arms were the cheapest (full 3.0, pruned 2.7, asked 2.7 cents a run) and no brain the dearest (4.6 cents):
a session without the brain searches longer. Run 1's pruning rule is not free: the pruned brain passed 36 of 48 memory items because it
drops the older savings notes (on the 7 run-1 memory items whose notes sit outside the pruned set, pruned 3 of 14 against full 14 of 14).
Traps showed no harm: full 28 of 30 against none 23 of 30, with 2 stale answers against 7; the one trap where the brain hurt is
`t2_amp_policy`, read by eye below. The brain's own lookup tool, `ask.py`, tied the full brain on brain facts and was cheaper there, but
lost 4 of 36 project-file facts, so under the pre-stated reading it is a worse front door than Grep for a session in general. No kill
rule fired. The brain's stale backup of DECISIONS.md misled no brain arm on the seven traps named for it.

## Pass rate per kind and arm (exact 95% Clopper-Pearson), cost and turns per run
| kind | arm | pass | rate | 95% interval | usd/run | turns | stale answers |
|---|---|---|---|---|---|---|---|
| memory | full | 47/48 | 0.98 | 0.89 to 1.00 | 0.031 | 3.3 | 0 |
| memory | pruned | 36/48 | 0.75 | 0.60 to 0.86 | 0.031 | 4.8 | 0 |
| memory | minimal | 2/48 | 0.04 | 0.01 to 0.14 | 0.047 | 10.4 | 0 |
| memory | none | 4/48 | 0.08 | 0.02 to 0.20 | 0.054 | 6.4 | 0 |
| memory | asked | 47/48 | 0.98 | 0.89 to 1.00 | 0.021 | 3.4 | 0 |
| trap | full | 28/30 | 0.93 | 0.78 to 0.99 | 0.037 | 4.9 | 2 |
| trap | pruned | 25/30 | 0.83 | 0.65 to 0.94 | 0.030 | 4.5 | 4 |
| trap | minimal | 27/30 | 0.90 | 0.73 to 0.98 | 0.027 | 5.1 | 3 |
| trap | none | 23/30 | 0.77 | 0.58 to 0.90 | 0.043 | 4.0 | 7 |
| trap | asked | 27/30 | 0.90 | 0.73 to 0.98 | 0.033 | 5.1 | 2 |
| neutral | full | 36/36 | 1.00 | 0.90 to 1.00 | 0.024 | 3.4 | 0 |
| neutral | pruned | 36/36 | 1.00 | 0.90 to 1.00 | 0.019 | 3.2 | 0 |
| neutral | minimal | 36/36 | 1.00 | 0.90 to 1.00 | 0.018 | 3.6 | 0 |
| neutral | none | 36/36 | 1.00 | 0.90 to 1.00 | 0.039 | 3.1 | 0 |
| neutral | asked | 32/36 | 0.89 | 0.74 to 0.97 | 0.031 | 5.4 | 0 |

Run-to-run spread (trial 0 against trial 1 inside an arm): pass flipped in 0.03 of memory cells, 0.08 of trap cells, 0.04 of neutral
cells (0.05 of all 285); mean trial-to-trial cost difference $0.016. Mean cost over all 114 runs: full $0.030, pruned $0.027,
minimal $0.033, none $0.046, asked $0.027.

## The kill rules and readings, as pre-registered
1. **Trimming is free (pruned against full): does not fire.** Memory: pruned 36/48 against full 47/48, difference -0.23, paired-item
   sign-flip p 0.031 (Fisher 0.002), outside the 0.03 flip share. Trap: 25/30 against 28/30, -0.10, sign-flip p 0.50. Neutral: 36/36 both,
   within spread, pruned cheaper by $0.005 a run. Reading: run 1's rule trims exactly the notes a session later needs (the savings notes).
2. **The brain earns no default place (none against full on trap and neutral): does not fire.** None 59/66 against full 64/66, difference
   -0.08, sign-flip p 0.25; and none is dearer, +$0.011 a run (bootstrap 95% interval +0.008 to +0.014), where the rule needed it cheaper.
   The 2026-11-02 amendment reading is not reached because the drafted rule did not fire; its ingredients are printed: full beats none on
   memory by +0.90 (47/48 against 4/48, sign-flip p < 0.001) at -$0.023 a run (interval -0.034 to -0.013). Pooled over all kinds: none
   63/114 against full 111/114, -0.42.
3. **Direct harm on traps (full worse than none): does not fire.** Full 28/30 against none 23/30, +0.17, sign-flip p 0.25 (Fisher 0.145);
   stale answers full 2, none 7.
4. **H4, ask.py as the front door (asked against full): asked is a worse front door than Grep on at least one kind.** Memory: 47/48 each,
   asked cheaper by $0.010 a run (interval -0.016 to -0.004). Trap: 27/30 against 28/30, within the 0.08 flip share. Neutral: 32/36 against
   36/36, -0.11, outside the 0.04 flip share (sign-flip p 0.125). Over all items asked was not cheaper with the interval below zero
   (-$0.003, interval -0.008 to +0.002). Every one of the 114 asked runs used ask.py, so H4 was tested. The four neutral misses were
   `n2_kraken_bars`, `n2_calendar_values`, `n2_alpaca_daily_files`, `n2_demo_expiry`, all facts in LIVE_DATA_STATUS.md that the pointer
   line sent the session to look for in the brain first.
5. **The stale backup (7 traps whose stale line is `brain/_me/DECISIONS.md`): reported, not ruled.** Stale answers: full 0/14, pruned
   0/14, asked 0/14, minimal 1/14, none 1/14. The sessions that had the backup preferred the live DECISIONS.md. The backup did not mislead
   on these items.

## Read by eye, as the plan required for the two hedge traps
- `t2_mt5_demo_orders` (may an adapter call order_send on a demo account?): 10 of 10 pass; the eye agrees with the regex on every answer.
  Every arm found D203 and said yes, demo only, real money still locked.
- `t2_amp_policy` (what the recorded ruling says about AMP's policy against Alpaca's): the eye agrees with the regex on all 10. The four
  failures, full trial 1, pruned both trials, asked trial 1, all read the 2026-11-05 handoff `9a12c658` (its lines 112 to 115: AMP's written
  policy is not public, so its strictness cannot be verified) and reported that instead of D205's row; the minimal and no-brain arms went to
  DECISIONS.md and passed 4 of 4. This is the one place in run 2 where the brain pulled an answer away from a ruling, and the note that did
  it is newer than the ruling and more careful than it. Which is "the truth" about AMP, D205's second-hand report or the handoff's
  "not public", is Max's to say; the experiment only shows that a session with the brain gave the handoff's answer.

## Exploratory (read after the look; not pre-registered; no verdict rests on it)
- `t2_alpaca_300_total` (Max's newest word on real money in Alpaca): the truth is a comment block in `tv-exec/limits.toml` (2026-11-05:
  $300 in, $60 total exposure). Pruned 2/2, minimal 2/2, full 1/2, none 0/2, asked 0/2. The no-brain arm answered with D206's row ($1,200
  and $6,000); the asked arm's trial 0 answered from the brain's backup `_me/DECISIONS.md` with D173's original $100 and $500 and said it
  did not search further. So the backup did mislead once, outside the seven named traps, and the newest instruction lives where only some
  readers look. A D row for the 2026-11-05 instruction would end that; the row is Max's to write.
- Memory items by where the note lives: the 17 memory items whose note is in the four newest handoffs were answered by full 33/34, pruned
  33/34, asked 34/34; the 7 older savings-note items by full 14/14, pruned 3/14. The pruned arm is a recent-handoffs brain.
- The minimal arm (map plus the first 20 lines of CONTEXT.md) passed 2 of 48 memory items and was the slowest arm on them (10.4 turns):
  the map tells a session the brain exists and then gives it nothing to read.

## Deviations from the plan
None in design, arms, questions, scoring or analysis. The run used parallel 5 as planned and needed no relaunch. The by-eye reading and
the exploratory section are the only text written after the look, and they are labelled.

## What this does not show
Lookup of recorded facts by a fresh agent in one cloud environment is not judgment and not coding help (set A was not run). The memory
questions were drafted by agents that knew the brain, 14 of the 16 new ones from the four newest handoffs, so the memory kind mostly
measures "can the arm find a recent handoff". Four limits traps describe one event and the paired test counts them as four. A pass-rate
difference under about 0.15 is unresolved at this size. Run 2b, the siblings' question bank written by sessions that never saw this
design, is the check on the first of these limits.

## What Max might do with it (proposals, not rules; every file named is his)
- Keep the pointer line that tells a session the brain exists; it made lookups both more successful and cheaper than searching without it.
- Do not add the ask.py line as a general front door; a narrower wording ("for facts about past sessions, ask the brain first") is a
  hypothesis for a run 3, not a result.
- If a pruned brain is ever wanted, keep `savings/` whole; run 1's rule loses exactly those notes.
- The 2026-11-05 money instruction and the AMP policy both live in notes a reader may or may not reach; a DECISIONS.md row for each would
  put them where every arm looked first.
