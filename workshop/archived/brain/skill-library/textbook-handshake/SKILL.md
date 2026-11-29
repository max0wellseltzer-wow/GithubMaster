---
name: textbook-handshake
description: Trust a numeric tool only after it reproduces published results - a registry of textbook values (Black-Scholes 10.4506, t(4) 99.9% 7.173, Engle-Granger 5% -3.34, Dickey-Fuller 5% -2.86, normal 97.5% 1.959964), each with a book/paper source AND a page/table/eq. locator; handshake(fn, case_ids) runs the function on each case's inputs and reports PASS/FAIL with the deviation, and REFUSES any case without a citeable source. Use this whenever Max builds or changes a pricer, statistic, test, critical-value table or estimator, asks "is this implementation right?", "does it match the book?", or before a new tool's numbers are used in research. Pairs with plant-the-bug, fast-path-proof, clone-check, second-source and research-integrity.
---

# textbook-handshake

A selftest written by the same hand as the code checks the code against the author's beliefs. A handshake checks it against the literature: the tool must reproduce numbers someone else printed, to a stated tolerance, before anything downstream may lean on it. A "known value" with no page or table behind it is refused, because an unsourced expected value is just a second guess.

## The tool (ships with this skill)

`handshake.py` + `handshake_registry.json` - pure stdlib, selftest 8/8:

```
from handshake import handshake, trusted, report
res = handshake(price, ["bs_call_atm", "bs_put_atm"])   # fn(**case["inputs"]) per case
print(report(res)); assert trusted(res)
python handshake.py --list        # every case, value, tolerance, source check
python handshake.py --selftest
```

- Case = `{id, what, inputs, value, tolerance, source}` (+ optional `note`, `reproduced_by`). Status per case: PASS / FAIL (with `deviation`) / REFUSED (unknown id, no source, or source with no page/table/eq./appendix/section locator) / ERROR (the function raised).
- `trusted(results)` is True only if every requested case PASSES - one refusal means not trusted.
- Seeds: BS call/put ATM, t(4) 0.999, EG 2-variable 5%, DF constant 5%, normal 0.975. The BS cases are evaluations of the cited formula (marked in `note`), not printed table entries.
- Selftest: a correct BS passes, a planted sign error in d2 fails by more than 1, the library's own `options-iv` price() passes, unsourced cases are refused.

## Uses and limits

Add a case whenever you copy a value from a book or paper: id, the exact inputs, the printed value, a tolerance matching its printed precision, and "Author (year) Title, Table N". Adapt signatures with a lambda (`lambda test, level, **_: CRIT[level]`). Limits: a handshake proves the tool matches the cases tried, not every input; printed tables are rounded, so tolerance must not be tighter than the print; the registry's sources were entered from memory of standard tables - open the book once before relying on a new case.
