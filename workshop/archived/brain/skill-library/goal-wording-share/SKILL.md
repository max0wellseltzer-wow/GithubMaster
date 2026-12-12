---
name: goal-wording-share
description: Use this whenever the detector at harnesses/stay-on-goal/goal-drift-detector.md must be checked against several wordings of the goal.
---

# goal-wording-share

1. `grep -o '^- E[0-9]* \[[A-Z_-]*\]' tv-blend/errata.md | cut -d' ' -f3 | sort | uniq -c` counts errata entries per class.
2. `wc -l data/forward/screen_picks.jsonl` counts recorded screen runs.
3. State the goal three ways. Under each, tag every class as goal or method.
4. Report the method share per wording. A share that swings means the wording decides the count.

Born from: goal-drift. Lens: Shannon's restatement. Parents: detector-not-the-drift, prime-carry-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
