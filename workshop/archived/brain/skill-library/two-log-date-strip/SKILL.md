---
name: two-log-date-strip
description: Draws one count per date for brain/_the-move/move-log.md and tv-forge/progress.txt without linking entries. Use this whenever the two logs are read as one story.
---

# two-log-date-strip

1. The obvious skill merges both logs into one timeline. Ban it; this skill may only count dates and never pair entries.
2. Run `grep -o '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]' brain/_the-move/move-log.md tv-forge/progress.txt | sort | uniq -c`.
3. Mark dates present in only one file. Each is a question, such as what the other log shows for that day.
4. List the questions and stop. Make no claim that one log explains the other.

Born from: cagewright. Lens: Leonardo's saper vedere. Parents: crucible-note-reads-vs-progress, errata-date-strip.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
