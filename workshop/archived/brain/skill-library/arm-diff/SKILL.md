---
name: arm-diff
description: Show line by line what changed between two prompt versions and flag changed lines using rule words such as never, must, or only. Use when an optimizer or person rewrites a prompt that steers Claude.
---

# arm-diff

`python -I -B scripts/armdiff.py OLD NEW`: each is a text file, or a JSON list of lines.

Parents: prompt-change-audit x 'never change a rule without asking Max'

Status: Tool: its selftest passes; its usefulness here is not yet measured.
