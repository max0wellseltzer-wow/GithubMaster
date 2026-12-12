---
name: joint-deletion-check
description: Test removing several 'useless' lines together, since lines that are each safe to remove may not be safe to remove at once. Use after any line-by-line cut.
---

# joint-deletion-check

1. Build the version without all candidate lines.
2. Score it on unseen cases against the full version.
3. Add back the line whose return helps most; stop when the difference vanishes.

Parents: Colosseum: four lines each removable, yet the key line alone scored 13 against 15

Status: Method only: not yet tested on this project.
