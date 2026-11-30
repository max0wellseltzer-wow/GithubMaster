---
name: triage-dependency-order
description: Order test fixes by what other tests depend on, then by cheapness. Use this whenever many tests fail together.
---

# triage-dependency-order

1. Map failing tests to shared helpers by grepping imports.
2. Mark deps in CLAIMS.json.
3. Run `pk.py order CLAIMS.json`.
4. Fix foundations first, then cheap deciders, and leave headline failures for last.

Parents: keystone-find (load-bearing nodes) x kin-selection (benefit to dependents) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.
