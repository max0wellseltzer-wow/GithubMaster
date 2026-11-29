---
name: significance-budget
description: Keep an append-only ledger of significance spent per test family - Bonferroni-style alpha spending (family-wise error <= alpha) or Foster-Stine alpha-investing (mFDR <= alpha, rejections earn wealth back) - with alpha spent and alpha left per family, and REFUSE a new test once the budget is gone. Turns "how many things have we tried?" into a number that cannot be reset quietly. Use this whenever a new screen, signal, condition or variant is about to be tested on the same data, when Max asks "how many tests have we run on this?", "is there any significance left?", "can we try one more?", before every scan in an ongoing research lane, and when a family of tests grows one at a time (sequentially, so a batch correction cannot be applied at the end). Paper-only research. Pairs with fdr-control, pre-register, fork-audit, deflated-sharpe and forward-score.
---
# significance-budget

## The problem (deep mine C, checked against main 2026-10-16)
The OSS_RESEARCH plan listed "a published remaining-significance budget" and the inspiration list asked for a
"significance budget meter in doctor (alpha spent/left)". Main has after-the-fact corrections (Reality Check, SPA,
Romano-Wolf in tv-tests/harness/multitest.py; fdr-control for a batch of p-values) but nothing that counts tests
as they happen. Research lanes test conditions one at a time over days, so the batch never exists to be corrected:
20 tests at 0.05 on null data give at least one "discovery" 64% of the time (this tool's selftest: 0.645).

## Procedure
1. Name the family = one question on one dataset ("RSI-style entry conditions on US stocks 2015-2026"). Open it
   once with a rule and alpha. A family is never reopened or reset; new data = a new family.
2. Pick the rule: `spending` when any false discovery is costly (go/no-go, FWER <= alpha); `investing` for an
   exploration lane (mFDR <= alpha; each rejection pays wealth back, so a lane that finds real effects can keep testing).
3. BEFORE computing a p-value, choose the test's level. Then run the test and log level and p together with
   `test`. Choosing the level after seeing p voids the guarantee.
4. REFUSED (exit 2) means the family is out of significance: stop, or move the idea to forward testing
   (forward-score / sprt-sequential), where fresh data is a fresh family.
5. Report `status` beside any "significant" claim from the family.

## The tool
```
python sigbudget.py open   budget.jsonl --family rsi_screens --rule spending --alpha 0.05
OPENED rsi_screens: spending, alpha 0.05
python sigbudget.py test   budget.jsonl --family rsi_screens --name rsi30_vol --level 0.01 --p 0.004
REJECT rsi30_vol at level 0.01 (p 0.004); left 0.04
python sigbudget.py test   budget.jsonl --family rsi_screens --name one_more --level 0.05 --p 0.01
REFUSED: level 0.05 > alpha left 0.04          (exit 2, the refusal is logged too)
python sigbudget.py status budget.jsonl
python sigbudget.py --selftest
```
Ledger: JSON lines, LF, appended only; `status` replays it so counts cannot drift from the log.

## Proof (planted worlds, selftest 10/10)
No budget: 20 null tests at 0.05 -> FWER 0.645 (theory 0.64). Spending 0.05 over 20 tests -> FWER 0.050.
Alpha-investing, all-null, 16000 worlds -> mFDR 0.044; with 30% real effects 3.4 rejections/world at mFDR 0.034.
Cost/payout arithmetic, refusal when spent, replay counts, no reset, LF bytes checked.
Planted 5, caught 5 (cost a instead of a/(1-a), double payout, refusal disabled, reject at 2x level, reset allowed).

## Limits
It is an honour ledger: it cannot see tests you never log. The union bound is valid under any dependence but
conservative; alpha-investing controls mFDR, not FWER. Pairs with fdr-control (a finished batch),
pre-register and fork-audit (what was planned vs run), deflated-sharpe.

## Provenance
- skill-foundry dry run 2026-10-16: `significance-budget: PASSES ALL GATES` (finder top hit lineage-ledger norm 0.27 vs 0.6; metaphor BUILD; no collision).
- Concrete use: open one family per screener research lane (e.g. Max's condition scans in tv-screener) and log each new condition's level and p before it is reported; today the count of conditions tried is reconstructed by hand from transcripts.
