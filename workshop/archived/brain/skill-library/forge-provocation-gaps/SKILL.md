---
name: forge-provocation-gaps
description: Use this whenever tv-forge/progress.txt is trusted as the session record. It states one deliberately false line, sees which cited decisions fail to support it, and reports what the log never records.
---

# forge-provocation-gaps

1. Count the decision numbers cited with `grep -o "D[0-9][0-9]*" tv-forge/progress.txt | sort | uniq -c | sort -rn | head -5`.
2. State a false line, for example that D165 was never granted, and mark every sentence that would then break.
3. Note which cited decisions have no reason written in the file.
4. Report what is absent, such as failed attempts and gaps between sessions, and leave the file unchanged.

Born from: negative-space. Lens: De Bono provocation. Parents: crucible-note-reads-vs-progress, write-ahead-log.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
