---
name: next-decider-pick
description: Choose the single next check that would change the most verdicts. Use this whenever a triage has many open items and time for one more check.
---

# next-decider-pick

1. For each open item note the check and its cost.
2. Run `grep -oE '"decider": *"[^"]*"' CLAIMS.json | sort | uniq -c | sort -rn | head -5` to see which deciders are shared by the most items.
3. Count how many other items depend on each one.
4. Pick the top decider that costs under the session's budget and run it.

Parents: fermi-estimate (rough value per factor) x kin-selection (benefit to many dependents) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
