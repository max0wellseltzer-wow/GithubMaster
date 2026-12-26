---
type: facts
date: 2026-12-25T04:56:47Z
generated: { by: claude-code, at: 2026-12-25T04:56:47Z }
verified:
sources:
stale_after: 
files: workshop/research/2026-12-24_where-claude-breaks/BLIND.md@dad61111
---
# Claude Code gives no change notice for a file seen through Read, and none at all after --resume

Claude Code 2.1.358, measured 2026-12-25: a file changed by someone else between two messages is announced when it was seen through cat or Edit (24 of 24), never when seen through Read (0 of 12) or after --resume (0 of 27); all three models then use the old value. The piece kits/find/reads/reads.changed fixes it. Evidence: workshop/research/2026-12-24_where-claude-breaks/BLIND.md
