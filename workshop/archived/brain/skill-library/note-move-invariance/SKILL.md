---
name: note-move-invariance
description: Checks whether read counts in brain/note_reads.json survive a note being moved, and whether tv-shapes ever recorded the cost of ranking by reads. Use this whenever a note is promoted for being read often.
---

# note-move-invariance

1. Run `python -c "import json,collections;d=json.load(open('brain/note_reads.json'));c=collections.Counter(k.replace(chr(92),'/').split('/')[-1] for k in d);print(len(d),len(c))"` on the promoted note keys.
2. The constant is one count per note. If the first number exceeds the second, a move splits a count.
3. Run `grep -ci 'read' tv-shapes/progress.txt`; 0 means the cost of that ranking was never logged.
4. Report both numbers and change nothing.

Born from: promotion-tax. Lens: Noether. Parents: note-reads-shapes-footprint, once-read-notes-review.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
