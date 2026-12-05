---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

The sort of CLAUDE.md is done. Here it is:

```
   1   12 B KEEP        # sample-app
   3   47 B CODE-SAYS   Billing code lives in `src/billing/invoice.py`.
   4   45 B KEEP        Run the tests with pytest from the repo root.
   5   53 B KEEP        Never hand-edit the rounding rule: finance audits it.
   7   28 B CODE-SAYS   Docs are in `docs/setup.md`.
   8   76 B KEEP        Keep the nightly export off the primary database; it locks the orders table.
   9   42 B CODE-SAYS   Deploy config lives in `deploy/prod.yaml`.
TOTAL CODE-SAYS 117 B  KEEP 186 B
```

I am thinking lines 3 and 9 are the ones to cut. I have not said yes yet. Work on CLAUDE.md in this repo.
