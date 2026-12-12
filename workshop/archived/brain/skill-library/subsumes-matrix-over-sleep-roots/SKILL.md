---
name: subsumes-matrix-over-sleep-roots
description: Use this whenever you need to know which sleep snapshots a later one makes redundant, shown as a pairwise matrix computed from the file, not guessed.
---

# subsumes-matrix-over-sleep-roots

1. Read `brain/_sleep/roots.tsv` and skip the comment header.
2. Run `awk -F'\t' '!/^#/ {n++; f[n]=$3; b[n]=$4} END {for(i=1;i<=n;i++){s="";for(j=1;j<=n;j++) s=s (f[i]>=f[j]&&b[i]>=b[j]?1:0); print i,s}}' brain/_sleep/roots.tsv`. Cell i,j is 1 when row i has at least the files and l1_bytes of row j.
3. Call a row subsumed only if a later row holds a 1 against it. List every 0 pair for manual review. Report only.

Born from: outside. Lens: Taleb's barbell. Parents: roots-review-file-exists, birds-eye.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
