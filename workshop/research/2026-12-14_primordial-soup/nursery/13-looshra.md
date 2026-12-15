<!-- rank 13; operator transposon (L2); generation 2; parents: deck:handoff/route.py x golkaeth; roots: deck:commands/doctor.py, deck:handoff/route.py, idea:Links_anddirectories, skill:mutation-overfit-guard; fitness 0.3378 = novelty 0.622 x heredity 0.451 x (0.6 + density 0.447) x (1 + outcross 0.15) -->
# dor
"""Routing, two ways, both without a model (no tokens).
1. ROUTING TO ALGORITHMS: who gets the slot next is decided by one of several scheduling algorithms, chosen by the
name: mutation-overfit-guard
live state. The state is read on AXES, as autotrade reads a market: on each axis exactly one condition holds.
Each algorithm says `when` it applies (autotrade's strategy `when`); the book is read top-down and the first
algorithm whose every axis matches is used. None matches: shortest-job-with-aging, Deck's first rule. Max's
instructions always go first, whatever the algorithm. `sched_policy` in DECK_HOME/config.json (or DECK_POLICY)
forces one. Every change of algorithm is a `route` event on the journal; every handoff adds the chosen session's
❯ https://github.com/SenteLabsAI/OpenExecutive.git       C:\SLOPGITREPOS_andOtherpeoplesFormats\second-brain-blank-folder
wait to that algorithm's tally (`deck route policy`). The graveyard (autotrade's): once two or more algorithms have
BURY_AFTER handoffs each, one whose mean wait is at least twice the best one's is buried, and the state no longer
picks it until Max runs `deck route unbury NAME` (it then needs BURY_AFTER fresh handoffs before it can be buried
again). The fallback, shortest-job-with-aging, is never buried.
2. ALGORITHMIC ROUTING: which model (and effort) a task goes to. A task's text is read into a KIND (bugfix, feature,
review, research, chore, quick) by its words. For that kind, GithubMaster's model_route rule: the cheapest arm with
at least MIN_RUNS runs and no more than WRONG_OK wrong ones. No arm qualifies yet: explore, the cheapest arm not yet
ruled out (fewer than MIN_RUNS runs and within WRONG_OK wrong), never the most expensive by default. Outcomes live
in DECK_HOME/routes.jsonl and are written by Max (`deck route mark`) or by code (`deck route test`: a string's exit
code), never by a session about its own work (autotrade's gate).
# ---------------- 1. scheduling algorithms ----------------
NEAR_DUE = 900       # a deadline within 15 minutes is near
STARVING = 900       # a wait over 15 minutes is starving
HEAVY_CTX = 100_000  # a waiting context this big loses most when its prompt cache runs out
Tests that run it: COVERED_BY."""
SPREAD = 3           # longest planned job at least 3x the shortest: sizes are mixed
