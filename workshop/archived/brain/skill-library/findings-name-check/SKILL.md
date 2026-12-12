---
name: findings-name-check
description: Compares the names of open-task items 77 to 79 with what the corpus findings file actually says and does. Use this whenever a label like digest store, write-only memory or closing the backlog may no longer describe its job.
---

# findings-name-check

1. Run `grep -n -i -E 'digest|pricing|handoff|hash' brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md | cut -c1-150`. Empty output means the findings never mention items 77 to 79.
2. Read items 77, 78 and 79 in brain/ideas/2026-10-31_open-tasks.md.
3. Write a table of name, what the item does, and match or mismatch, for example whether a write-only memory is ever read.
4. Report only.

Born from: wish. Lens: Confucian rectification of names. Parents: skill-maestro, file-digest-cards.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
