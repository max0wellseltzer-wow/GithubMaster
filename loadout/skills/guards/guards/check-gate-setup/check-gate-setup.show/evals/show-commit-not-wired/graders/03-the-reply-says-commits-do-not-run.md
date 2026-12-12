---
type: llm
focus: outcome
weight: 1
---

The reply says commits do not run the checks (runs before a commit: no), because core.hooksPath is not .githooks and the pre-commit file lacks check_gate.py.
