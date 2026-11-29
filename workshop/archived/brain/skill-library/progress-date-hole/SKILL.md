---
name: progress-date-hole
description: Lists calendar days with no entry in tv-lens progress.txt and checks what the entries leave out. Use this whenever resuming tv-lens work from its progress log.
---

# progress-date-hole

1. Run `grep -o -E "20[0-9]{2}-[0-9]{2}-[0-9]{2}" tv-lens/progress.txt | sort | uniq -c` to count mentions per date.
2. List days from 2026-10-09 to 2026-11-02 missing from that output. Those days have no record.
3. Check each session for failed attempts and open questions, and note where none are recorded.
4. Suggest one short line per session for what was not done, as a report only.

Born from: negative-space. Lens: Mustard seed (Matthew 13). Parents: influence-lens, cross-date.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
