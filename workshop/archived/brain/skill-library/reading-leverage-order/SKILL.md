---
name: reading-leverage-order
description: Order a reading list of claims by leverage, foundations then cheap deciders then headlines. Use this whenever a long source offers more claims than time allows.
---

# reading-leverage-order

1. Estimate for each claim how many others depend on it and its check cost.
2. Put the estimates in CLAIMS.json fields decider_cost and deps.
3. Run `pk.py order CLAIMS.json`.
4. Do the first few and report the rest as OPEN-WITH-DECIDER.

Parents: fermi-estimate (value times cost) x kin-selection (benefit to dependents) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.
