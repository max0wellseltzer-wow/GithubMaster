---
name: decision-count-cage
description: Bans the obvious summary of idea decisions against forward progress and allows only counts. Use this whenever a planned skill looks sure to fail before it starts and prose would hide the cause.
---

# decision-count-cage

1. Ban any skill that summarizes idea decisions into progress notes, and allow only plain counts.
2. From the repo root, run `python -c "print(sum('DROP' in l for l in open('brain/ideas/2026-11-02_idea-decisions.md',encoding='utf-8')), sum(1 for _ in open('tv-forward/progress.txt',encoding='utf-8')))"`, which prints the DROP line count, then the progress line count.
3. Report those two numbers and one sentence on why dividing one by the other could mislead, since the decisions file has 744 lines and progress.txt has 23.
4. Never write to either file.

Born from: cagewright. Lens: Klein's premortem. Parents: dated-counts-only-cage, code-cage.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
