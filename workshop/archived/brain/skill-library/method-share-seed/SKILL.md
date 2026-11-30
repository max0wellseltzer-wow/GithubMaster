---
name: method-share-seed
description: Compares sleep-manifest rows for skill files with tv-lens error classes. Use this whenever work feels mostly about method.
---

# method-share-seed

1. Count skill rows against all rows with `awk -F'\t' '!/^#/{t++} $1 ~ /skill-/{s++} END{print s+0, t}' brain/_sleep/manifest.tsv`.
2. Count error classes with `grep -oE '\[[A-Z-]+\]' tv-lens/errata.md | sort | uniq -c | sort -n | head -3`.
3. Name the class with the fewest entries as the seed, and say which other entries it could cover.
4. Report only. Skill-row share is method work, errata entries are goal work.

Born from: goal-drift. Lens: Mustard seed (Matthew 13). Parents: manifest-unlisted-files, goal-versus-method-count.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
