---
name: next-step-recovery-scorer
description: Use this whenever a receipts note must be scored for whether its next step can be recovered, so a crash on one item stays counted.
---

# next-step-recovery-scorer

1. Count the notes and those mentioning a next step with `python -c "import glob;f=glob.glob('receipts/*.md');print(len(f),sum('next' in open(x,encoding='utf-8',errors='ignore').read().lower() for x in f))"`, which prints the total and then the matching count.
2. Score each note 1 if a stranger could act on its next step, 0 if not, and CRASH if unreadable, as item 46 did on its 5th.
3. Keep CRASH in the denominator so 4 of 5 is never reported as 4 of 4.
4. Write each reason in the report so later readers inherit why. Edit nothing in receipts.

Born from: empty-job. Lens: Seventh generation (Haudenosaunee). Parents: skill-maestro, decision-menu.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
