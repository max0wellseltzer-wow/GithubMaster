---
type: decisions
date: 2026-12-18T12:12:00Z
generated: { by: claude-code, at: 2026-12-18T12:12:00Z }
verified:
sources:
stale_after: 
replaces: memory/decisions/2026/2026-12-14_1855_prs-open-ready-and-merge-after-the-readiness-check.md
---
# Merge before CI when recommending an immediate merge

Max, 2026-12-18: merge before the CI checks if and only if you recommend an immediate merge (Claude's check VERIFY OK on the PR head). Otherwise wait for queue_status READY. Written in flow block merge-self.
