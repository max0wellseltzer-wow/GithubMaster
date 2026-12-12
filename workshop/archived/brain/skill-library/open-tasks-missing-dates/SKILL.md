---
name: open-tasks-missing-dates
description: Use this whenever you must judge what open-tasks.md never records, such as when a task opened, who owns it, or what proof closes it, and compare what shows with what hides.
---

# open-tasks-missing-dates

1. Run `awk '/^- /{t++} /^- .*20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]/{d++} /DONE|done/{m++} END{print t+0" tasks, "d+0" dated, "m+0" marked done"}' brain/ideas/2026-10-31_open-tasks.md`.
2. Read the ROOT CAUSE item. List what it shows (25 claude.exe, memory figures) and what it conceals (the suspect is unverified).
3. Report the gap and propose fields for Max. Change nothing.

Born from: negative-space. Lens: Zahir and batin. Parents: open-steps-sweep, skill-maestro.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
