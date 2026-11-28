---
name: prompt-change-audit
description: Show a plain diff of what an optimizer changed in a prompt, with its score change, before anyone adopts it. Use whenever an automatic process rewrites text that steers Claude.
---

# prompt-change-audit

1. Diff old and new by line.
2. Mark each line that alters what is allowed, not just how it is said.
3. Rule-bearing changes go to Max, however good the score.

Parents: Audit warning on automated optimization x 'never change a rule without asking Max'. Source: https://tianpan.co/blog/2026/04/16/automated-prompt-optimization-dspy-mipro

Status: Method only: not yet tested on this project.
