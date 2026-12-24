---
type: failures
date: 2026-12-24T00:04:44Z
generated: { by: claude-code, at: 2026-12-24T00:04:44Z }
verified:
sources:
  - session 82dcc524
stale_after: 
---
# Auto mode refuses read-only Bash calls that chain several commands

2026-12-23: in auto mode the classifier refused, as Auto-Mode Bypass, read-only calls that chained git status, cat of logs, ls and git show in one command, and kill %1. The same reads as single-purpose calls (one git status; Read on a log) passed. Keep each Bash call to one purpose; read files with Read. A refusal is not a lockout: if the read is still needed, ask Max.
