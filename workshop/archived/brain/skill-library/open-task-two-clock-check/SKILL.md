---
name: open-task-two-clock-check
description: Checks whether bi-temporal stamps would do real work on the open tasks file, separating true-since from learned-on, and says plainly where it is only analogy. Use this whenever an old open task is acted on.
---

# open-task-two-clock-check

1. Run `awk '/^- /{t++} /20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]/{d++} END{print t" tasks, "d" dated lines, "NR" total"}' brain/ideas/2026-10-31_open-tasks.md`.
2. For tasks that state a fact, such as the ROOT CAUSE entry, write the true-since and learned-on dates. There the idea does real work.
3. For plain to-dos with no claim, say it is analogy only and stop.
4. Propose one trace per task, a visible line such as a learned-on date, for the next worker. Report only; do not edit.

Born from: mechanism. Lens: Stigmergy. Parents: skill-maestro, open-steps-sweep.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
