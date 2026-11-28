---
name: review-no-praise
description: Ask for review output with faults only and treat missing faults as unfinished. Use this whenever a review comes back as mostly compliments.
---

# review-no-praise

1. Run `pk.py overclaim` on the review text.
2. Count praise words and fault statements.
3. If the faults are fewer than a few, resend with the instruction to list failures only.
4. Keep both responses and compare.

Parents: inner-critic (harshest question) x redaction (blank praise, see what remains) x REFEREE

Status: Method using protocol-kit's commands; not yet tested on this project.
