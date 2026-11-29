---
name: failed-run-backtrace
description: Use this whenever PLAN.md leans on a skill tool, to start from the 2 failed runs and walk back to who or what was forced to act.
---

# failed-run-backtrace

1. Run `grep -n -i 'fail' brain/library/skill-tools-proof/real_runs.txt | head -10; grep -c '^- kill:' plans/PLAN.md`.
2. Take each failed run as given and search plans/PLAN.md for the tool name to find the step that required it.
3. Name the forced party there, such as a deadline, a missing file or an unrefreshed memory. Cite lines.
4. Research only. Make no market claim.

Born from: market-fire. Lens: Shannon's inversion. Parents: skill-maestro, forgery-plan.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
