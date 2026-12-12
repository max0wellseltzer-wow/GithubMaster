---
name: metamorphic-test
description: Test a function whose correct output is unknown (no oracle) with metamorphic relations - transform the input and check how the output must relate - using built-ins (scale-invariance, scale-equivariance, permutation-invariance, shift-equivariance, shift-invariance, reversal, duplication, monotonicity) or custom relations, on seeded random inputs, reporting each violated relation with a shrunk smallest counter-example. Use this whenever Max writes or reviews a statistic, indicator, scorer or metric (Sharpe, volatility, ranks, a feature) and asks "how do I test this when I don't know the right answer?", wants property tests without a reference implementation, or suspects an off-by-one or an order dependence - and whenever code scores long and short trades (a short must earn exactly minus the long on the same path, in every exit branch; check_side_mirror). Pairs with plant-the-bug, mutation-audit, conserve-check, numbers-pass and symmetry-break.
---

# metamorphic-test

Seed: Max's nature-inspired prompt on codon redundancy. Many different codons spell the same amino acid, so many different inputs must give the same protein. Metamorphic testing (T.Y. Chen, Cheung & Yiu, 1998; survey: Segura et al., IEEE TSE 2016) makes this a test method. When you cannot know f(x), you can often still know how f(T(x)) must relate to f(x). A Sharpe ratio must not change when returns are doubled. A mean must move by c when every input moves by c. A volatility must not depend on the order of returns. A violated relation proves a bug without needing an oracle.

## The tool (ships with this skill)

`metamorphic.py`, pure stdlib. Selftest 8/8: a correct mean() holds all 6 relations it should over 200 inputs each. A planted off-by-one mean (it divides by n+1) is caught and shrunk to the one-element counter-example x = [0.0]. A planted order-dependent mean is caught with a counter-example of at most 2 elements.

```
from metamorphic import check, report, Relation, BUILTIN
rep = check(my_stat, ["scale-equivariance", "shift-equivariance", "permutation-invariance"], trials=300)
print(report(rep))   # held / VIOLATED with x, the transform parameter, f(x), f(T(x)) or the exception
custom = Relation("negation", lambda x, rng: ([-v for v in x], None), lambda a, b, p: abs(a + b) < 1e-9)
python metamorphic.py path/to/module.py:func scale-invariance,reversal   # exit 1 on a violation
python metamorphic.py --selftest
```

- Pick only the relations your function should obey. std() obeys shift-invariance but violates shift-equivariance, and an EWMA violates reversal by design. A violation means either a bug or a relation that does not apply.
- An exception raised by f counts as a violation. Counter-examples are shrunk by dropping elements, then by replacing values with simpler ones (0, plus or minus 1, rounded).

## Side mirror: long vs short on the same path (added 2026-10-24)

The bug a long-only test cannot see. tv-tests errata E23 (2026-10-21, found by GT199's mirror test, L5556): a
short's return was `entry/exit - 1` instead of `1 - exit/entry`, so a 10% fall scored +11.1% and a 10% rise -9.1%.
The fix first missed the time-limit exit (L5762: "still uses entry_price / last - 1 for shorts") - one relation,
every exit branch.
```
from metamorphic import check_side_mirror
# trade(path, side, **cfg) -> (return, exit_reason, exit_index); path[0] = entry price
rep = check_side_mirror(trade, [{"stop": .03}, {"target": .04}, {"limit": 3}], cover=("stop", "target", "time"))
rep["violations"]   # same-path / reflected / coverage / exception, with the cfg, reason and price path
```
- same-path: when long and short on P exit at the same bar, short(P) == -long(P) (catches a time-limit exit).
- reflected: short on P == long on 2*entry - P (stops and targets exit at the same bar there; exact when they are
  set symmetrically about the entry price).
- coverage: every reason in `cover` must be compared at least once, or that exit branch is a violation.
Real run 2026-10-24, read-only, tv-tests harness/exits.py `walk()` on flat bars (adapter
scratchpad\mirror_real.py): `compared per exit branch: {'time_limit': 547, 'stop': 140, 'target': 123}` and 0
violations. Selftest planted E23 in the time exit only and in the stop exit only; both caught, plus the bare
`entry/exit - 1` vs `1 - exit/entry` pair.
Limit: a trailing stop measured from the running extreme is not exactly mirrored by the reflection; compare it
through same-path (force the same exit bar) or say it was not covered.

## Uses and limits

Passing every relation does not prove the function is correct. A function that returns a constant satisfies most invariances. Pair this with one hand-worked value (`numbers-pass`) and a check that the test can fail (`plant-the-bug`). The built-in inputs are lists of floats of length 1 to 20. For other signatures, pass custom Relations, and adjust min_len if the function needs at least 2 points. Comparisons use a relative tolerance of 1e-7, so heavy float cancellation can produce a false violation. Check the counter-example before blaming the code.
