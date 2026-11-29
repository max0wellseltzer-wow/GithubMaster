---
name: archive-never-delete-check
description: Check that no file in brain/_archive was deleted in git history. Use this whenever Max asks if the never-delete promise holds.
---

# archive-never-delete-check

1. Run git log --diff-filter=D --name-only --format=%h -- brain/_archive.
2. Count results.
3. Print each deleted path with sha and date, or print none found.

Parents: archive-without-bloat (keep history) x chain-fork-guard (append-only) x HONESTY name the decider and run it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
