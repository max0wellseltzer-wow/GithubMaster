---
name: settled-mention-since
description: Counts how often each settled topic returns in the record after the date it was settled, which settled.tsv never records. Use this whenever a topic in brain/_sleep/settled.tsv comes up again and you must know if it is being re-asked.
---

# settled-mention-since

1. Take the topic word and date of each row in C:/Autotrade/brain/_sleep/settled.tsv ("dials", "design-rules"; both 2026-10-27).
2. Run `git -C C:/Autotrade log --since=2026-10-28 -i --grep="<topic>" --oneline | wc -l`, then `grep -c -i "<topic>" C:/Autotrade/DECISIONS.md`.
3. Report per topic the commits and DECISIONS.md hits after the date. The file keeps no count of re-asks; this number is the missing column. Do not edit the file.

Born from: negative-space. Lens: pilot. Parents: review-items-settled, never-lose-wish-resolver.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.
