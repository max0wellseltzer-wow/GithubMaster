---
name: fork-audit
description: AFTER a run, compare the pre-registration with what was actually executed and list every fork in the garden of forking paths - changed data window (shortened, extended, shifted), added or dropped filters, extra variants, a different metric or hypothesis, a loosened alpha, a changed stopping rule, interim looks before a fixed-n stop, unreported and unregistered fields - each with its direction and whether the run disclosed it, and a verdict CLEAN, DISCLOSED DEVIATIONS or UNDISCLOSED FORKS. Use this whenever Max reports or reads a result that had a pre-registration, before promoting a pass to forward testing, or when a result looks too good and the plan may have drifted. Pairs with pre-register, deflated-sharpe, pbo-overfit and forward-score.
---

# fork-audit

This reverses **pre-register**. pre-register fixes the plan before the data exists. fork-audit runs after the data and checks whether the plan that ran is the plan that was frozen. A pre-registration is only worth something if the run kept to it.

## The tool (ships with this skill)

`fork_audit.py` - pure stdlib, selftest 7 checks with planted forks.

```
python fork_audit.py plans/PREREG_x.md experiments/x_receipt.json    # exits 1 on UNDISCLOSED FORKS
python fork_audit.py PREREG.md receipt.md --json
from fork_audit import audit, parse_spec, render
```

- **Inputs** can be JSON (flat, or nested under `config`/`params`/`plan`) or markdown and receipt text using `key: value` lines (bullets and **bold** are fine) or `## Key` headings. Aliases map common names to one field: window/sample/period become `data_window`, significance becomes `alpha`, peeks/looks become `interim_looks`, and so on.
- **Fields compared**: hypothesis, metric, data_window (with direction: start or end moved, shortened, extended or shifted), universe, filters and variants (as sets: what was added and dropped, and whether more variants raised the multiplicity), stopping_rule, alpha (loosened or tightened), plus any other field. Fields the plan fixed but the run never reports, and fields the run used but the plan never fixed, are forks too.
- **Peeking**: if the run had more `interim_looks` than the plan allowed and the stopping rule is not sequential (SPRT, group-sequential, interim), it is flagged as peeked.
- **Disclosure**: list the changed fields in the run record's `disclosed:` or `deviations:` field. The verdict is UNDISCLOSED FORKS if any deviation is undisclosed, and DISCLOSED DEVIATIONS if all are disclosed.

## Uses and limits

- DISCLOSED DEVIATIONS does not mean the result is clean. It means the reader has been told. Each disclosed fork still spends evidence: deflate for extra variants with deflated-sharpe, and treat a moved window as a new, unregistered test.
- The tool compares only what was written down. A fork made in code without changing the receipt is invisible to it. Freeze the scoring code's sha256 with `prereg.py freeze` and record the hash in the receipt.
- Paper-only research discipline. It judges the process, not the edge.
