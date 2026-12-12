---
name: gates-beat-steering-check
description: Checks that a steered plan still runs verify before novelty and does not skip a gate to chase a find. Use this whenever a plan has exciting leads.
---

# gates-beat-steering-check

1. List the plan steps in order.
2. Run `pk.py gates CLAIMS.json` on the claims file.
3. Flag any claim called new without VERIFY first or without queries.
4. Return the flagged list.

Parents: controlled-fire (S0 to S3 with a finite gate) x rule-edit-gate (hold risky edits) x STEERING

Status: Method using protocol-kit's commands; not yet tested on this project.
