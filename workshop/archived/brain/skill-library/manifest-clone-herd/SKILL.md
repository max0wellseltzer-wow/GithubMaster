---
name: manifest-clone-herd
description: Use this whenever the sleep manifest may hold the same content under several paths, to see which clones crowd the fresh files in each tier.
---

# manifest-clone-herd

1. Run `awk -F'\t' '!/^#/{print $3}' brain/_sleep/manifest.tsv | sort | uniq -d | wc -l` to count sha12 values listed more than once.
2. Run `awk -F'\t' '!/^#/{n[$2]++} END{for(t in n)print t,n[t]}' brain/_sleep/manifest.tsv` for rows per tier.
3. State the trade, since copies add safety but cost bytes, and list repeated rows with the newest modified date.
4. Report only.

Born from: outside. Lens: TRIZ. Parents: manifest-unlisted-files, manifest-tier-load-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
