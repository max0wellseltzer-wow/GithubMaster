---
name: tilt-meter
description: Measure whether the next decision changes after a loss - pair every decision's outcome with the size of the decision that follows it (qty, risk, stake, number of trades), compare the mean next size after losses with after wins, and test the gap with a seeded permutation of the outcome labels; TILT-UP (sizing up after losses, chasing), TILT-DOWN (shrinking after losses) or STEADY. Use this whenever Max reviews a paper-trade or betting ledger, asks whether he or an agent "chases losses" or "gets scared after a loss", wants to check that a sizing rule is actually followed after drawdowns, or audits a session's decisions after failures. Pairs with bid-ask-trade, position-sizer and kelly-sizing.
---
# tilt-meter

## The pitch [IMAGINED]
A poker player who just lost a big pot with the best hand is "on tilt": the next hands are played bigger and
looser, as if the cards owed them. Nobody on tilt feels it; the chip stacks show it.

## The mechanism [REAL]
Sort decisions by time, pair each outcome with the NEXT decision's size, skip zero outcomes, and take the gap
mean(size after loss) - mean(size after win). Shuffling the loss/win labels over the same sizes gives a two-sided
permutation p (floor 1/(sims+1)). Why it matters here: a paper record is only a test of the RULE if the rule set
the sizes. bid-ask-trade records each paper trade's qty and its net result; position-sizer, kelly-sizing and
vol-targeting say what the size should be; nothing checks the record for sizes that follow the last result instead.
The same test reads an agent's decision log (outcome = did the step pass, action = how many files it touched next).

Closest live skill and the difference: the metaphor gate found nothing above 50%; finder top hit markov-chain (norm
0.26) models state transitions of one sequence; it does not test whether a numeric action depends on the previous
outcome's sign.

## Procedure
1. Export decisions as JSONL with the outcome field (sign matters) and the action-size field; add `--time-field`
   if the file is not already in order.
2. Run the tool. STEADY (exit 0): no detectable dependence of size on the last result. TILT-UP or TILT-DOWN
   (exit 1): sizes follow results - check them against the sizing rule before trusting the record's P&L as the
   rule's P&L.
3. Exit 2 refuses fewer than `--min-group` pairs (default 3) after losses or after wins, or non-numeric values.

## Tool
```
python tilt_meter.py decisions.jsonl [--outcome-field outcome] [--action-field action] [--time-field t] [--json]
  tilt-meter: TILT-UP  (permutation p 0.00125 at alpha 0.05)
    next action after a loss 2.3 (n 7) vs after a win 1.017 (n 6) (x2.26)
python tilt_meter.py --selftest     # 7 PASS lines, SELFTEST OK
```
(Demo rows are invented.) Read-only.

## Proof
Selftest 7/7. Planted 7, caught 7 (action read from the same row instead of the next, zero outcomes counted, gap
sign flipped, TILT-DOWN never reported, one-sided permutation, group-size refusal removed, time sort removed).

## Provenance
skill-foundry dry run 2026-10-16: `tilt-meter: PASSES ALL GATES (dry run - nothing created)` (top finder hit
markov-chain norm 0.26).

Pairs with bid-ask-trade, position-sizer, kelly-sizing, vol-targeting, list-position-bias.
