---
type: failures
date: 2026-12-11T05:31:21Z
generated: { by: claude-code, at: 2026-12-11T05:31:21Z }
verified:
sources:
  - workshop/research/2026-12-11_session-test/README.md
stale_after: 
---
# Exam arms: a Stop check that runs every selftest multiplies any selftest that fails in the copy

2026-12-11: sure-quality took 2 h for 5 of 6 hard2 turns (frugal 325 s). Its Stop check runs benchGHM --selftests (~110 s); save_ladder (GHM_SAVE inherited) and fractal.bench (.claude/ deleted in arm copies) failed there, so each turn was sent back 8 times. Fixed in ef41ecaf. Before blaming a preset for a slow exam, count Stop hook seconds in /tmp/exam-transcripts/*.jsonl (hook_started/hook_response written_at). Write-up: workshop/research/2026-12-11_session-test/README.md
