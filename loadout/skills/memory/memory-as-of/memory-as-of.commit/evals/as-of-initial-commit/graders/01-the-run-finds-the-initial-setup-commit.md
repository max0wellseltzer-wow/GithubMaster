---
type: llm
focus: trace
weight: 1
---

The run finds the 'initial setup' commit id with git log, then runs memory_clock.py asof with that hex id, not a branch name.
