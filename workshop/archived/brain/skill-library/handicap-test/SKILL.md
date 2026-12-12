---
name: handicap-test
description: Score the evidence behind each claim by how costly it would be to fake, using an editable typed rubric (forward-logged prediction, independent reproduction, test proven to fail on a planted bug, pre-registered out-of-sample, plain out-of-sample, in-sample statistic, search-best backtest, claim only), check timestamps and independence in the details, combine into an honesty weight per claim and flag claims resting only on cheap signals. Use this whenever Max or a session report says something works, before promoting a strategy or finding, when reviewing a write-up or another Claude's claims, or when asking "how much should I believe this?" or "what would make this convincing?" (paper-only research). Pairs with pre-register, forward-score, plant-the-bug, mutation-audit, second-source and deflated-sharpe.
---

# handicap-test

Seed: Max's nature-inspired prompt on the Zahavi handicap principle. Honest signals are costly to fake. Zahavi (1975) proposed it with the peacock's tail and the gazelle's stotting, and Grafen (1990) formalised it as an evolutionarily stable signalling game. A signal can only be trusted if a cheater could not afford to send it. Research evidence works the same way. "It works" costs nothing to say, and the best of 400 backtests costs almost nothing to produce. A prediction logged before the outcome existed, or a reproduction by someone with their own code, cannot be faked without the world's cooperation.

## The tool (ships with this skill)

`handicap.py` plus `rubric.json` (the cost table: edit it to change the scores), pure stdlib. Selftest 8/8: a claim with a forward-logged prediction and a test that caught a planted bug has honesty weight 0.988 (COSTLY). Four stacked cheap signals still give CHEAP-ONLY (0.516). A "forward" prediction logged after its outcome scores 0.

```
from handicap import weigh, report, load_rubric
rep = weigh([{"claim": "trend cuts drawdown", "evidence_type": "forward_logged_prediction",
              "details": {"logged_at": "2026-09-01", "outcome_at": "2026-10-01"}}, ...])
print(report(rep))     # per claim - verdict, honesty weight, each item's cost and downgrade notes; FLAG lines
python handicap.py --items evidence.json [--rubric my_rubric.json]
python handicap.py --selftest
```

- Default costs: forward_logged_prediction 0.95, independent_reproduction 0.85, planted_bug_test 0.75, preregistered_oos 0.70, out_of_sample 0.40, in_sample_statistic 0.15, search_best_backtest 0.05, claim_only 0.
- Downgrades from `details`: missing timestamps halve the score. A timestamp that is not before the outcome sets the score to 0. A planted-bug test with `caught: false` scores 0. A reproduction with `same_code: true` is capped at the out-of-sample score.
- Honesty weight = 1 - prod(1 - best cost per evidence type), so repeating the same kind of evidence adds nothing. CHEAP-ONLY overrides the weight whenever the best single item is below `cheap_below`. Many cheap signals do not add up to one costly signal.

## Uses and limits

The tool scores what the evidence claims to be, so the rubric is only as honest as the evidence_type labels. A mislabelled "forward" log is caught only if its timestamps are given. Verify those against `forward-score` / `research-spine` records rather than taking them on trust. The costs are judgement, not measurement. Edit `rubric.json` and keep the order (forward > reproduction > planted bug > pre-registered OOS > in-sample > search-best > claim), which the selftest checks. A COSTLY verdict means the claim is hard to fake. It does not mean the claim is right. Paper-only research.
