---
name: manifest-l1-newer-than-row
description: Finds L1 rules in brain/_sleep/manifest.tsv whose latest git commit is newer than the modified date the manifest holds, since the manifest names no owner or reviewer. Use this whenever you rely on the L1 rows.
---

# manifest-l1-newer-than-row

1. List the 16 L1 rows with `awk -F'\t' '$2=="L1"{print $1, $5}' C:/Autotrade/brain/_sleep/manifest.tsv`.
2. For each non-`~` path run `git -C C:/Autotrade log -1 --format=%cs -- <path>`.
3. Flag rows where the commit date is later than column 5. The manifest has no field for who changed a file or who checks it, so print the last author with `--format=%an` as the missing column.
4. Report flagged rows only. Never edit the rule files themselves.

Born from: negative-space. Lens: pilot. Parents: submodule-since-last-look, recent-writes.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
