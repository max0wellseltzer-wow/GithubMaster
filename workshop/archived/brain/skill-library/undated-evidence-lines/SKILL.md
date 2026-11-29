---
name: undated-evidence-lines
description: Lists lines in the mess note with no clock time. Use this whenever a cause is argued from notes that cannot order the 23:07 reboot against the stop line.
---

# undated-evidence-lines

1. Run `awk '{n=gsub(/[0-9][0-9]:[0-9][0-9]/,"&"); if(n==0) print NR}' brain/ideas/2026-11-01_what-caused-the-mess.md` to print line numbers lacking an HH:MM.
2. For each such line, report who saw it, by which command, and when. The file records none of these.
3. State the owed test as a comparison of boot time with the stop line time.

Born from: negative-space. Lens: Git and Merkle trees. Parents: stop-line-contrary-count, petrie-seriation.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
