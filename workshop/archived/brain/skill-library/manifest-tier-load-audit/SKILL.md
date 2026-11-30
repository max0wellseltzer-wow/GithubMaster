---
name: manifest-tier-load-audit
description: Add up the bytes in each tier of the sleep manifest and judge whether the always-loaded tier is too heavy. Use this whenever the L1 or L2 set is being reconsidered.
---

# manifest-tier-load-audit

1. Sum the bytes per tier with `awk -F'\t' '!/^#/{s[$2]+=$4; n[$2]++} END{for(t in s) print t, n[t], s[t]}' brain/_sleep/manifest.tsv | sort`.
2. List the L1 files by size with `awk -F'\t' '$2=="L1"{print $4, $1}' brain/_sleep/manifest.tsv | sort -rn`.
3. Report the law-file count and total bytes against the 6 KB and 50 KB marks.
4. Suggest, never apply, which L1 file could move down a tier.

Born from: round-one. Lens: pilot. Parents: backup-witness, alert-forge.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
