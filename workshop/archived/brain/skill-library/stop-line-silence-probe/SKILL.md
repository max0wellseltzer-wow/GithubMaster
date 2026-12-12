---
name: stop-line-silence-probe
description: Use this whenever a note says an action may or may not have run, to design the harmless case whose evidence would differ.
---

# stop-line-silence-probe

1. Split the note into claims with `grep -n -i -E 'reboot|PID|stop|Correction|owed' brain/ideas/2026-11-01_what-caused-the-mess.md | cut -c1-120`. Each hit is one claim.
2. For each claim, write the trace that exists only if the stop line ran, such as a marker timestamp before 23:07.
3. Propose a forced firing, a dry marker line, and state what the guard must refuse, namely a verdict of "ran" with no marker.
4. Report the case. Do not run it.

Born from: register. Lens: Zhuangzi's skilled butcher. Parents: blocker-provenance, stop-line-contrary-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
