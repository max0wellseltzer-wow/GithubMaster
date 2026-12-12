---
name: handoff-sessions-per-hash
description: Counts handoffs per session hash, since one session wrote several files hours apart. Use this whenever the newest handoff is assumed to be the current one.
---

# handoff-sessions-per-hash

1. Run `ls brain/handoffs | cut -d_ -f3 | cut -d. -f1 | sort | uniq -c | sort -rn | head -n 5` to see which hashes repeat.
2. Before reading, drop the assumption that the last filename is the live state, and order by date and time.
3. For a repeated hash, read only the first and last file headings in brain/handoffs and report whether the later one supersedes. Edit nothing.

Born from: birth-by-use. Lens: Rumi's polishing. Parents: chain-query, handoff-presupposition-list.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
