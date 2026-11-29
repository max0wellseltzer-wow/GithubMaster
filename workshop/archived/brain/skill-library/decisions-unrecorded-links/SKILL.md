---
name: decisions-unrecorded-links
description: Use this whenever DECISIONS.md needs a check for missing links, such as an id gap or a superseding entry that does not name the id it replaces. Reports gaps only and changes nothing.
---

# decisions-unrecorded-links

1. Run `grep -o '^| D[0-9]\+' DECISIONS.md | cut -c4- | sort -n | uniq | awk 'NR>1 && $1!=p+1{print "gap after D" p ", next D" $1} {p=$1}'` from the repo root to list each id gap.
2. Run `grep -n -i 'supersed' DECISIONS.md | cut -c1-140 | head -20` to list entries that claim to supersede an older one.
3. For each superseding entry, check whether its line names the old id, and list the ones that do not.
4. Run the crucible protocol on each gap: state it, name the record that would close it, and keep it only if the file cannot show that record. Print the kept gaps in chat.

Born from: negative-space. Lens: TRIZ. Parents: plant-the-bug, land-a-change.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): every id gap and supersession is on the record; found nothing (HARVEST_2026-11-05.md).
