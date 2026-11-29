---
name: handoff-shared-heading-set
description: Searches brain/handoffs for the smallest set of headings that every handoff already obeys, plus how many each session wrote. Use this whenever a new handoff template is proposed.
---

# handoff-shared-heading-set

1. Run `grep -h '^## ' brain/handoffs/*.md | sort | uniq -c | awk -v n=$(ls brain/handoffs | wc -l) '$1>=n'` to list headings present in every file.
2. Count members with `ls brain/handoffs | cut -d_ -f3 | sort | uniq -c | sort -rn`, one row per session id.
3. Try sets of one to three headings and keep only those covering every file. Report the smallest.
4. Say which of rule-setter, monitor and sanction the folder shows no trace of, with counts. Report only.

Born from: register. Lens: Ostrom. Parents: handoff-sessions-per-hash, handoff-presupposition-list.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
