---
type: failures
date: 2026-12-15T04:20:39Z
generated: { by: claude-code, at: 2026-12-15T04:20:39Z }
verified:
sources:
stale_after: 
replaces: memory/failures/2026/2026-12-11_0531_exam-arms-a-stop-check-that-runs-every-selftest-multiplies-a.md
---
# Exam arms Stop check: status 2026-12-15 (claims re-checked)

Re-check of 2026-12-11_0531 line 12. Stop check time: python -B workshop/bench/benchGHM.py --selftests took 9m18s wall (user 3m51s, SELFTESTS OK (904)) on 2026-12-15 while other workers ran, so the note's ~110 s is not reproduced here; read it as minutes, load-dependent. Arm copies: benchGHM.py line 1757 still does shutil.rmtree(copy / '.claude') when an arm is set, and armsGHM.py has no .claude line; apply_arm then restores the preset's pieces, so fractal.bench failing in a copy is not ruled out by code read alone. Fix: ef41ecaf per the old note (not re-run here). Open: no arm-copy run was made.
