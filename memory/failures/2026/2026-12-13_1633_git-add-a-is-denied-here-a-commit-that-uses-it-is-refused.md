---
type: failures
date: 2026-12-13T16:33:00Z
generated: { by: claude-code, at: 2026-12-13T16:33:00Z }
verified:
sources:
stale_after: 
---
# git add -A is denied here; a commit that uses it is refused

settings.json denies Bash(git add -A*) and --all. A commit command chaining it reads as a refused commit. Stage named paths. Seen 2026-12-13 (PR 328).
