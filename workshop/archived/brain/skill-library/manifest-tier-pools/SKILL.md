---
name: manifest-tier-pools
description: Use this whenever you need the sleep manifest checked in separate tier pools, so a path recorded twice with different hashes shows up as a conflict in its own pool.
---

# manifest-tier-pools

1. Run `awk -F'\t' 'NR>1{print $2}' brain/_sleep/manifest.tsv | sort | uniq -c` to size each tier pool.
2. Run `awk -F'\t' 'NR>1{print $1}' brain/_sleep/manifest.tsv | sort | uniq -d | head -n 10` to list paths recorded more than once.
3. Check sha12 values for those paths inside each tier pool, keep whichever check variant flags more conflicts, and report it. Edit nothing.

Born from: outside. Lens: Socratic elenchus. Parents: manifest-tier-load-audit, manifest-clone-herd.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
