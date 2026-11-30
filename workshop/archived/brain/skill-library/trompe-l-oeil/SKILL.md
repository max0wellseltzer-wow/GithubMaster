---
name: trompe-l-oeil
description: Detects results that only look like success (constant outputs, placeholder values, echoed input columns, too-smooth series, stub functions returning constants, zero-test passes). Use this whenever Max is shown a green result, a table of scores or a function that seems done. Pairs with vacuous-success-audit, weak-assert-scan, decorative-check and pov-core.
---

# trompe-l-oeil

An EPISTEMIC lens of the point-of-view family (engine: pov-core). A trompe-l'oeil is paint that passes for a real object. This lens looks for success that is painted on. In tables it finds constant columns, placeholder numbers (-1, 42, 999, 1234, ...), a column that echoes another, and TODO/TBD strings. In series it finds stuck feeds (exact repeat runs) and perfectly straight lines. In text it finds "ran 0 tests", "0 passed" and "skipped". In code (via ast) it finds stub functions, functions that return a constant or their own input, `assert True`, and `except: pass`.

## The tool (ships with this skill)

```
python trompe_l_oeil.py --selftest
python trompe_l_oeil.py <items.json|table.csv|series|text|code.py> [--json]
```
```python
from trompe_l_oeil import apply
apply("C:/path/module.py")["stats"]   # marks, types (stub, constant, echo, vacuous, swallow, ...)
```
Example: `[trompe-l-oeil] (text) 1 painted-on success mark(s): fake-pass`

## Uses and limits

- These are surface marks. A clean report means none of the listed tricks were found. It does not prove the result is real.
- A placeholder number can be a legitimate value, so check every hit before acting on it.
- Code is parsed and never run. Trading results are paper-only research.
