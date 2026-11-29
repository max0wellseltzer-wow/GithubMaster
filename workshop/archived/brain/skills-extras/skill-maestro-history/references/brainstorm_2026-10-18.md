# SKILL Maestro brainstorm, 2026-10-18

the user: "improve skill-maestro use this entire conversation and 12 other things, concepts, or ideas to inspire your
brainstorming session". Every idea below gets a mechanism, a verdict (BUILD now, LATER, NO) and, for BUILD, the
test that proves it pays. An idea that cannot name its test is not built (the code-cage rule: ship plain if the
cage does not pay rent).

## What this conversation taught (the evidence)

| # | observed in this session | consequence for Maestro |
|---|---|---|
| L1 | Both test runs on GT175 needed a plain restatement of the user's words before the right skills appeared ("count-min-sketch" ranked 2nd for an impostor lab). | Restating should be automatic, not a hint in the docs. |
| L2 | Keyword traps: "card" pulled concept-card, "divergence" pulled gated-divergence, "decision" pulled decision-renumber. A tester rated concept-card `wrong`. | A `wrong` rating must stop the same trap next time on a similar task, not only lower the skill everywhere. |
| L3 | plan-closure was invisible: the two libraries differ by 40 skills. | Fixed 2026-10-18 (`--project`); keep a check that both libraries are read. |
| L4 | The baseline (no skill) runs were strong; what Maestro added was receipts and a named passed-over skill every time (18/18 vs 14/18). | Keep receipts central; do not let new features bury them. |
| L5 | The real gain is Claude judging a 40-skill pool, not the keyword rank (9/58 vs 40/58). | Spend effort on making the POOL better (recall) and the sheet easier to judge. |
| L6 | the user's asks arrive mid-turn and in bursts; context ran out once and was compacted. | The sheet must be short, carry forward through the ledger, and say what to read whole vs skim. |
| L7 | "Do not start the plan, just perfect it" / "Stop means stop spending": scope words matter. | The sheet should carry the task's own don'ts so the chosen skills do not drift past them. |
| L8 | The tests found a real tv-lens defect (surprise rate 3.05% vs 2%) because a skill (self-attacking-referee) was chosen to measure a judge. | Prefer skills that make a check fail-able; the verify role must be on every sheet. |

## Twelve outside ideas

| # | idea | mechanism in Maestro | verdict | test that proves it pays |
|---|---|---|---|---|
| 1 | Query expansion with a thesaurus (library science's controlled vocabulary) | the user's own glossary (max-lexicon `glossary.json`: "the pen", "cycle", "land"...) adds the meaning words of any alias found in the task | BUILD | pool@40 and finder@3 on held-out the user prompts must not drop, and should rise |
| 2 | Pseudo-relevance feedback (Rocchio, information retrieval) | take the top 5 hits' description words as a second query | BUILD | same probe gate |
| 3 | Reciprocal rank fusion (combining search engines) | fuse the rankings of the variant queries (raw, lexicon, feedback, plain restatement) by 1/(60+rank) | BUILD | same probe gate; fused pool must contain raw pool's acceptable hits |
| 4 | Immune memory (an antibody per past infection) | a `wrong` rating stores the task's words; a later task sharing them demotes that skill; `useful` does the opposite | BUILD | selftest: a planted `wrong` on "concept card review" demotes concept-card for "review the plan cards" but not for "lint concept cards" |
| 5 | Case-based reasoning / a chess opening book | the most similar past rated run (word Jaccard) contributes its useful skills to CONSIDER even if keywords miss them | BUILD (inside 4) | selftest: a useful skill from a similar past task enters the pool though its words never match |
| 6 | Maximal marginal relevance (diversity in search results) | among near-ties (fit within MARGIN), prefer a skill from a family not yet on the sheet | BUILD | selftest: two same-family near-ties plus a third family within margin -> the sheet shows two families |
| 7 | An orchestra's sections | every sheet covers understand, build and VERIFY; when no chosen skill is a checker, the best checker in the pool is added and marked | BUILD | selftest: a pool with no checker in the top N gets one added from the pool, flagged ROLE_ADDED |
| 8 | Mise en place (a chef lays out tools before cooking) | the sheet prints each chosen skill's first command line, lifted from its SKILL.md, and its SKILL.md length, so reading cost is visible before reading | BUILD | selftest: the command extracted from a fixture SKILL.md equals the fenced line |
| 9 | Flow (Csikszentmihalyi): challenge matched to skill, a clear next step | the motivation line: the first move is one concrete command that runs in minutes, plus the task's stop condition | BUILD (inside 8) | the sheet always ends with FIRST MOVE naming a runnable command or a file to open |
| 10 | Multi-armed bandits (Thompson sampling) | exploration: unrated skills get an uncertainty bonus, rated ones their Beta posterior | LATER: needs dozens of ratings; the shared ledger held 9 on 2026-10-18 (6 unused, 2 useful, 1 fascinating, 0 wrong), so a bandit would only be noise | revisit when the ledger holds 200 ratings |
| 11 | Spaced repetition (Leitner boxes) | resurface skills unused for a long time when they fit | NO for now: overlaps the novelty term already in WEIGH; leitner-recheck exists for claims | |
| 12 | Kaizen / PDCA (plan, do, check, act) | `eval` writes its result to the ledger with the code hash, and `trend` prints the history, so every change to Maestro shows its effect | BUILD | eval rows accumulate; a change whose held-out numbers fall is reverted |
| 13 | Scope words as guardrails (from L7; the restriction-matrix skill) | the sheet repeats the task's own don't / do not / never / only clauses under STAY INSIDE | BUILD | selftest: "do not start the plan, just perfect it" yields the clause on the sheet |

Not built, said plainly: bandits (10) and spaced repetition (11). Re-fitting the weights from ratings (the user's
feedback loop) waits for enough ratings; the immune memory (4) and opening book (5) are its first, safe form,
because they use ratings without fitting free parameters.
