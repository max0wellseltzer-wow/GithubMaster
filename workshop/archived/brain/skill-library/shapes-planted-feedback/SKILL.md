---
name: shapes-planted-feedback
description: Use this whenever tv-shapes results are reported, to count tries, null runs and planted bad checks, and name any reader who never sees the progress log.
---

# shapes-planted-feedback

1. Run `grep -n -i 'try\|attempt\|null\|planted' tv-shapes/progress.txt | tail -30` to list tries, null runs and planted checks.
2. Run `grep -c -i 'planted' tv-shapes/progress.txt` to count planted bad checks, and `ls tv-shapes/tests | wc -l` to count test files.
3. Run `grep -n -i 'expect' tv-shapes/tests.json | head -20` to check whether any case is marked to fail on purpose.
4. Run `grep -n -i 'progress' tv-shapes/CLAUDE.md` to see which reader the file tells to read the progress log.
5. Print the counts and the reader gap. No tv-shapes file changes.

Born from: register. Lens: Meadows on information flows. Parents: finder-tries-counter, note-reads-shapes-footprint.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
