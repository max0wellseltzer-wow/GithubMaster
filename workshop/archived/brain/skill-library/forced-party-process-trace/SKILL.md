---
name: forced-party-process-trace
description: Searches tv-tests/tests.json for process, kill and reboot checks and sets them beside the owed test in the mess note. Use this whenever you ask which process or memory was forced to act and what its records show.
---

# forced-party-process-trace

1. Run `grep -n -i 'kill\|pid\|reboot\|stop' tv-tests/tests.json | cut -c1-120 | head -20`.
2. Run `grep -n -i 'owed\|cannot tell' brain/ideas/2026-11-01_what-caused-the-mess.md | cut -c1-160`.
3. Name the forced party and say whether any test record would show it acting. Research only; report the gap.

Born from: market-fire. Lens: Alexander's fifteen properties. Parents: dead-lane-check, mohs-scratch.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
