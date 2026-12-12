---
name: skill-copies-size-tally
description: Use this whenever you need to find parallel copies in skills-archive, meaning entries with identical byte sizes that may differ in wording, and to check them against README.md.
---

# skill-copies-size-tally

1. Count the entries in skills-archive: `ls skills-archive | wc -l`, expecting the 53 named in its facts.
2. Group entries by byte size to find repeated sizes: `ls -l skills-archive | awk 'NR>1{print $5, $NF}' | sort -n | awk '{s[$1]=s[$1]" "$2; c[$1]++} END{for(k in c) if(c[k]>1) print k, s[k]}'`
3. For each repeated size, compare the wording of those entries, noting which lines differ.
4. Read skills-archive/README.md and report any repeated-size entry it does not name. Equal size is only a proxy for copied wording, so this is not a semantic measure.

Born from: fascination. Lens: Sutta oral transmission. Parents: skill-maestro, archive-skill-mention-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
