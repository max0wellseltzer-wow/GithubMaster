---
name: fuse-key-reach
description: Reports which keys in tv-exec/limits.toml no file in .claude/agents names. Use this whenever limits or agents change.
---

# fuse-key-reach

1. Banned: the obvious limit-compliance auditor. This skill only counts names, never values, and edits nothing.
2. List keys with `grep -oE '^[a-z_]+' tv-exec/limits.toml | sort -u`.
3. Count mentions per agent with `grep -ciE 'max_total_loss|limits.toml' .claude/agents/*.md`.
4. Report keys with zero mentions as signed but unread by every agent.

Born from: cagewright. Lens: Synectics. Parents: limits-key-census, colosseum-wins-vs-signed-limits.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
