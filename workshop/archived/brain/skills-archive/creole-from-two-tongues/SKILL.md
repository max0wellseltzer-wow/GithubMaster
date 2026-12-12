---
name: creole-from-two-tongues
description: One shared grammar for two rule notations - an infix screener style (close > sma(close, 50) and rsi(14) < 30 or not (volume < 1e6)) and an s-expression style ((or (and (> close (sma close 50)) ...))) - both parse to one AST with correct precedence; translate either way with exact round trips, and test two rules (either notation) for equivalence by evaluating both on seeded random environments where each function is a fixed pseudo-random function, giving EQUIVALENT (no counterexample in N trials - not a proof) or DIFFERENT with the counterexample. Use this whenever a rule is moved between the screener and a solver or s-expression tool, Max asks "are these two rules the same?", a rule is rewritten by hand or by a model, or a rule must be printed in the other notation. Pairs with screener-ask, metamorphic-test and test-expectation-oracle.
---

# creole-from-two-tongues

Catalogue name: `creole-from-two-tongues` (#99; #95 in the 2026-10-13 doc, "screener rules x Z3 sutra": a creole that both parents' speakers understand).

## The problem

CATALOG_JUDGED.md row 99 (2026-10-16) is UNBUILT: "merge the screener-rule and Z3 notations into one grammar". Screener rules are written infix. Solver-side and Lisp-style tools want s-expressions. Every hand translation can quietly turn an `and` into an `or`, or drop a `not`'s parentheses. An equivalence check that runs both rules on the same random inputs catches those mistakes without trusting the translator.

## Procedure

1. Translate: `python creole.py to-sexpr "close > sma(close, 50) and rsi(14) < 30"`, or `to-infix "(...)"`.
2. After any hand or model rewrite of a rule, check it: `python creole.py equiv "OLD RULE" "NEW RULE"`. Exit 0 means EQUIVALENT; exit 1 means DIFFERENT, with a counterexample environment.
3. EQUIVALENT means no difference in N random trials. It is not a proof: ties such as > against >= on continuous draws are not seen. Pin edge cases with tolerance-edge.

## Tool

```
python creole.py to-sexpr "RULE" | to-infix "(RULE)" | ast "RULE"
python creole.py equiv "RULE_A" "RULE_B" [--trials 500] [--seed 1]
python creole.py --selftest
```
Output: `(or (and (> close (sma close 50)) (< (rsi 14) 30)) (not (< volume 1000000)))` and, for `equiv "a > b and c > d" "(or (> a b) (> c d))"`, `DIFFERENT after 2 trial(s); counterexample {'a': -59.7896, 'b': -91.9581, 'c': 15.3603, 'd': 88.9736}`.

Selftest: 11 checks (infix to s-expression, the same AST from both, both round trips, and over or precedence, arithmetic and unary minus, a mirrored comparison EQUIVALENT, strict against non-strict EQUIVALENT (the honest limit), and against or DIFFERENT, De Morgan, an incomplete rule raises). **Planted 1, caught 1.** Building `and` where `or` belongs failed 5 checks.

## Limits

The grammar covers comparisons, and/or/not, arithmetic, numbers, variables and function calls. It has no crosses_above-style temporal operators and no strings. Functions are opaque, so a rule that differs only in what sma means looks EQUIVALENT.

Pairs with screener-ask, metamorphic-test, tolerance-edge and test-expectation-oracle.

## Provenance

`skill-foundry dry run 2026-10-16: creole-from-two-tongues: PASSES ALL GATES`. Finder top hit: cron-parse, norm 0.20.
