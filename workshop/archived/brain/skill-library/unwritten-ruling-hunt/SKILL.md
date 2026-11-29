---
name: unwritten-ruling-hunt
description: Find choices made in recent brain files that have no row in the brain's decision list. Use this whenever the brain restructures itself and nobody wrote the reason down.
---

# unwritten-ruling-hunt

1. List recent changes with git log --since=7.days --name-status -- brain.
2. For each moved or new top-level brain folder, grep brain/_decisions.md and brain/CLAUDE.md for its name.
3. List structural changes with no matching row.
4. These are candidate rows for Max; do not add them.

Born from: round-one. Lens: pilot. Parents: recent-writes, decision-menu.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.
