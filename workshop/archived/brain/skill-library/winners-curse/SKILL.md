---
name: winners-curse
description: Say what forward edge the WINNER of a candidate set should be expected to keep - from each candidate's in-sample mean and standard error, estimate the real spread between candidates (method-of-moments tau^2), shrink every mean toward the group center (or toward zero) by its own noise share, and report the raw winner's expected edge and haircut, P(edge > 0) with the center's uncertainty included, whether the leader changes after shrinkage, and NO DETECTABLE SPREAD when the candidates differ by no more than their noise. Use this whenever Max is about to promote the best of several lookbacks, screens, models or plays to a forward test, quotes the winner's in-sample edge as the expected edge, asks "how much of this will survive", or sets a forward test's registered mu from a backtest winner. Pairs with deflated-sharpe, model-confidence-set and seed-crystal-playbook.
---
# winners-curse

## The pitch [IMAGINED]
In a sealed-bid auction for an oil lease, every bidder estimates the same unknown value with noise; the highest bid
belongs to the most over-optimistic estimate, so the winner tends to overpay. Auction theorists call it the
winner's curse. Picking the top backtest is winning that auction.

## The mechanism [REAL]
Empirical-Bayes normal-normal shrinkage. The sample variance of the k means is the real spread tau^2 plus the
average noise se^2; subtract to estimate tau^2 (floored at 0). Each candidate keeps (1 - B_i) of its distance from
the center, B_i = se_i^2/(se_i^2 + tau^2); the posterior variance adds the center's own uncertainty (Morris).
Why it matters here: the finders-discipline rule (memory: "report selection cost, never bare optimizers") and the
forward lane both need a number for "what should the winner keep". deflated-sharpe answers "is the best Sharpe
significant given N trials"; model-confidence-set answers "which are tied for best"; seed-crystal-playbook sets the
bar. None of them gives the EXPECTED forward edge of the chosen winner - the number a forward registration's mu
(and dead-reckoning-cone's course) should be set to, instead of the in-sample winner's mean.

Closest live skill and the difference: the metaphor gate found no skill above 0.17 coverage (sprt-sequential,
k-means); finder top hit noise-pick-force norm 0.17, which tests whether a selection procedure is biased on noise,
not how much of a winner's estimate is noise.

## Procedure
1. List every candidate looked at - not just the finalists - with its in-sample mean and standard error (HAC se
   for autocorrelated returns; hac-forward or signal-nulls give it).
2. Run the tool. Use `--center zero` when the honest prior is "no edge" (e.g. a fresh universe); the default
   center is the candidates' average.
3. Register the forward test with the SHRUNK winner value as its expected edge. If the leader changes, forward-test
   the shrunk leader too. NO DETECTABLE SPREAD means the choice among them is luck - pick on cost or simplicity.
4. Exit 0 report, 2 refused (fewer than 3 candidates, se <= 0, duplicate names, non-finite numbers).

## Tool
```
python winners_curse.py candidates.csv [--center mean|zero] [--json]
  winners-curse: raw winner lookback-20 0.42 -> expected 0.1467 (haircut 65%), P(edge > 0) 0.97
    6 candidates; center 0.1467; real spread tau 0 vs typical noise se 0.186
    NO DETECTABLE SPREAD - the candidates differ by no more than their noise; the winner is luck
    name                 raw        se    shrunk   P(>0)
    lookback-20          0.42      0.3    0.1467   0.97
    ...
python winners_curse.py --selftest     # 10 PASS lines, SELFTEST OK
```
(Demo numbers are invented.) Input CSV `name,mean,se` (header optional) or a JSON list.

## Proof
Selftest 10/10. Planted 8, caught 8 (noise not subtracted from the spread, variance divided by k, B inverted,
center uncertainty dropped, shrunk leader taken from raw, --center zero ignored, k = 2 allowed, se = 0 allowed).

## Provenance
skill-foundry dry run 2026-10-16: `winners-curse: PASSES ALL GATES (dry run - nothing created)` (top finder hit
noise-pick-force norm 0.17; metaphor gate BUILD, nearest sprt-sequential 0.17).

Pairs with deflated-sharpe, model-confidence-set, seed-crystal-playbook, dead-reckoning-cone, forward-score.
