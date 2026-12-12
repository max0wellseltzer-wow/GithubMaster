---
name: list-position-bias
description: Test whether a log of "free" choices was really decided by list position - from decisions logged as the options in the order shown plus the one picked (or n and the picked position), compare the mean picked position and the first-option share with a uniform free choice, give a position z with the exact (n^2-1)/12 variance and a seeded Monte Carlo p, and say FORCED-TOWARD-TOP, FORCED-TOWARD-BOTTOM or FREE. Use this whenever Max asks whether a session or he himself always takes the first suggestion, whether a ranked list's order decided what got built or forward-tested, whether "chosen" signals were just the top of a screener page, or wants to audit picks from menus, playbooks or candidate lists. Pairs with magicians-force, noise-pick-force and mate-choice-ranker.
---
# list-position-bias

Built as an OUT THERE extra under the working name "magicians-force"; renamed because the L_code_tests builder
landed a different magicians-force (seeded selection FUNCTIONS) first.

## The pitch [IMAGINED]
In card magic a force is a choice that feels free but was fixed - the spectator "picks any card" and takes the one
the magician's hands placed where fingers fall. The tell is not any single pick; it is that over many picks the
chosen card keeps coming from the same place.

## The mechanism [REAL]
Under a free choice among n listed options the picked position is uniform on 1..n, mean (n+1)/2, variance
(n^2-1)/12. Summing (pos - mean) over decisions with different n gives a position statistic whose z uses the summed
variances; a seeded Monte Carlo of uniform picks gives an exact-enough two-sided p for small samples (floor
1/(sims+1)). Decisions with one option carry no choice and are skipped. Why it matters here: candidate lists are
everywhere in this workspace - playbook-from-results ranks plays, the screener ranks picks, sessions offer "options
A-D" and Max asks for batch decision briefs (working-with-max memory). If the first item is taken far more than
1/n of the time, the list ORDER is doing the choosing, and the order came from whatever sort key was handy.

Closest live skills and the difference: magicians-force (finder norm 0.36) calls a seeded selection FUNCTION under
many seeds; noise-pick-force runs a selection PROCEDURE on seeded noise. Both need code to call. This skill needs
neither - it reads a LOG of real choices from shown lists (a person's, a session's) and asks whether the slot in
the list predicts the pick.

## Procedure
1. Log decisions as they happen: the options in the order they were shown, and the pick. (Reconstructing order
   afterwards invites the bias you are testing.)
2. Run the tool. FREE (exit 0) means no detectable position effect at `--alpha`; FORCED-TOWARD-TOP or -BOTTOM
   (exit 1) means position predicts the pick.
3. If forced: shuffle the presentation order next time, or show the sort key beside each item so the choice is
   made on the key and not the slot.

## Tool
```
python list_position_bias.py decisions.jsonl [--sims 5000] [--seed 1] [--alpha 0.05] [--json]
  list-position-bias: FORCED-TOWARD-TOP  (p 0.0016 at alpha 0.05)
    12 decisions; mean picked position 1.58 vs 2.88 if free
    first option picked 67% vs 22% if free; position z -3.29
python list_position_bias.py --selftest     # 12 PASS lines, SELFTEST OK
```
(Demo decisions are invented.) Lines are `{"options": [...], "picked": x}` or `{"n": 5, "pos": 1}`. Refuses a pick
not among its options, a position outside 1..n, a file with no real choice in it.

## Proof
Selftest 12/12. Planted 8, caught 8 (variance n^2/12, bottom bias never reported, one-sided Monte Carlo, single-
option decisions counted, 0-based position, p allowed to reach 0, position 0 accepted, first-share null 1/k).
Two survived the first selftest and earned the p-floor and position-0 cases.

## Provenance
skill-foundry dry run 2026-10-16: `list-position-bias: PASSES ALL GATES (dry run - nothing created)` (top finder
hit magicians-force norm 0.36; metaphor gate BUILD). The earlier run under the name magicians-force also passed,
but the foundry excludes a skill of the same name from its own comparison, so it could not see the name clash.

Pairs with magicians-force, noise-pick-force, mate-choice-ranker, playbook-from-results.
