---
name: sealed-judge-call
description: Call a judge with no tools, project memory or settings, and prove it can't see context. Use when an experiment needs a judge that hasn't read the answer.
---

# sealed-judge-call

1. Use the flags in `prompt-exam/scripts/exam.py`, from an empty folder.
2. Ask it what project names and paths it can see.
3. Check the input tokens are small. A leak invalidates the whole run.

Parents: Colosseum probe x CLAUDE.md loading

Status: Method only: not yet tested on this project.
