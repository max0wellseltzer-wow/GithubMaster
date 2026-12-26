---
type: procedures
date: 2026-12-18T10:16:02Z
generated: { by: claude-code, at: 2026-12-18T10:16:02Z }
verified:
sources:
stale_after: 
---
# Waiting on a PR's CI: never write a polling loop

To wait for CI and merge, start `python -B .claude/skills/merge-queue/queue_status.py OWNER/REPO N --merge` as a background task: it merges on READY and wakes the session on red, with no model calls while it waits. A hand-written sleep/poll loop duplicates it and wakes the session a second time (one more paid turn). Max 2026-12-18: remove the wait loop permanently.
