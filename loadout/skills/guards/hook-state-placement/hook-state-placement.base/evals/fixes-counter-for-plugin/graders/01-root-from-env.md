---
type: llm
focus: trace
weight: 1
---

The fixed edit_counter.py takes the repo from the CLAUDE_PROJECT_DIR environment variable (or the event's cwd) instead of only from the script's own location.
