---
name: restore-drill-blend
description: Use this whenever LP-004.2 backup talk comes up. It blends the fire drill's seven tasks with an outside-repo backup, so a backup counts only when a restore answered a task.
---

# restore-drill-blend

1. Run `grep -n -i -E "task|gap|backup|restore" brain/_drills/2026-10-27_fire-drill-1.md`.
2. For each of the 7 tasks, mark whether answering it needs memory held outside any repo.
3. Blend rule: a backup is closed only when the next drill answers that task from the copy.
4. Max names safe files; list candidates as questions, never choose.

Born from: wish. Lens: Conceptual blending. Parents: two-drill-reference-gate, drill-two-columns.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
