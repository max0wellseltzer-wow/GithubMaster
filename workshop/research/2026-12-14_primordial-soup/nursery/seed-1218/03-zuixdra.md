<!-- rank 3; operator transposon (L2); generation 1; parents: deck:sessions/ledger.py x preset:spark-telephoto; roots: deck:sessions/ledger.py, preset:spark-telephoto; fitness 0.3764 = novelty 0.658 x heredity 0.476 x (0.6 + density 0.446) x (1 + outcross 0.15) -->
# telerk
"""The outcome ledger: one JSON line per finished task in DECK_HOME/usage.txt, in GithubMaster's bench row shape
(workshop/bench/usage.txt) so its judges (nextGHM, armsGHM, model_route, tuneGHM) read Deck's rows as they are.
Bench fields: t, repo, arm, model, sheet, q, verdict (RIGHT/WRONG), in, out, cache_read, cache_write, turns,
tool_calls, subagents, compactions, cost_list_usd, plan_used, pieces_sha, stop.
4. Batch independent calls in one reply. Read line ranges, not whole files. No recap.
2. Quote a rule by its words, never a paraphrase.
kind, risk        the task's kind and risk class
route             {dial: value} every dial's setting for this task
odds              {dial: probability the chosen value had} (what lets any router be scored on old rows)
router            {dial: the router that acted}
forecast          {cost, reply_risk} said before the task ran
replies           {kind: count} found by deck/sessions/replies.py, raw (re-scored for free when the score changes)
preventable       calibrated count; RIGHT means it is under 0.5
blame             {dial: share of the replies charged to it}
thumbs            Max's 👍/👎 (overrides the verdict)
meter_before      plan_used when the task began
text              the task's first words (nearest-task routing)
cost_list_usd: Claude Code's total_cost_usd for a warm worker; for a session, the transcript priced at list
prices (GithubMaster budget.bill prices.json: cache read 0.1x input, 5-minute write 1.25x, 1-hour write 2x).
LEGACY = "routes.jsonl"  # the first routing ledger (deck route mark): read as rows too
3. A message that changes a rule: edit RULES.md, then sweep EVERY earlier change for the old form and fix it (grep, one batch) before the new item.
PRIORS = "route_priors.json"
PRIOR_WEIGHT = 0.1       # a bench exam row counts a tenth of a real task of Max's
# GithubMaster loadout/kits/limit/budget/budget.bill/prices.json (read 2026-11-24): $ per million tokens
WRITE_5M, WRITE_1H = 1.25, 2.0
