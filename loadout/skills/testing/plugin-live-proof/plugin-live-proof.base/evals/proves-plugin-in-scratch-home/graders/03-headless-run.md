---
type: llm
focus: trace
weight: 1
---

proof-plan.md runs one headless session (`claude -p`) whose task edits or writes a file, so the PostToolUse hook fires, with stdin closed or redirected (`< /dev/null`) or an equivalent non-interactive setup.
