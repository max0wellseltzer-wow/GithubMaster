---
name: roots-vs-forge-assumption
description: Use this whenever you need to test what brain/_sleep/roots.tsv silently assumes about a growing memory against the mistake classes recorded in tv-forge/errata.md, with the trade-off printed as numbers.
---

# roots-vs-forge-assumption

1. Run `awk -F'\t' '!/^#/{printf "%s %.1f bytes per file, %s items\n",$1,$4/$3,$5}' brain/_sleep/roots.tsv` to see whether bytes per file rises as files grow.
2. Run `grep -o -E '\[[A-Z_-]+\]' tv-forge/errata.md | sort | uniq -c | sort -rn | head` for the class counts.
3. Name the assumption, for example that a new root means changed content. Quote any errata row that supports or refutes it.
4. State what improves and what worsens, and one arrangement that keeps both.

Born from: counterweight. Lens: TRIZ. Parents: screener-promotion-vs-roots, since-last-sleep-diff.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
