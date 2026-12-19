---
type: failures
date: 2026-12-18T20:09:59Z
generated: { by: claude-code, at: 2026-12-18T20:09:59Z }
verified:
sources:
stale_after: 
---
# A bench arm named raw must pin what raw is

2026-12-18: after caveman.core tight went into spark-long, the caveman-vs-raw harness's raw arm (ghm preset apply spark-long) silently got the piece too; a haiku run and a 30-turn run compared two identical arms and read as TIE. Caught because raw's reply words halved against the earlier raw. Fix: the control arm applies the preset with presetGHM.apply(..., without=(piece,)) and the harness refuses a workspace whose hook does not match its arm.
