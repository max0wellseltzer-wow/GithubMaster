---
name: manifest-sha-recheck
description: Recomputes the sha12 of each row in brain/_sleep/manifest.tsv and lists rows whose file changed, moved or vanished since the manifest was written. Use this whenever the manifest is used as proof that memory files are unchanged.
---

# manifest-sha-recheck

1. The manifest has 279 data rows (L1 16, L2 32, L3 231). For each row whose path does not start with `~`, run `sha256sum <path> | cut -c1-12` from C:/Autotrade.
2. Compare to column 3 and the byte count in column 4. Rows with `~` open under C:/Users/Max/.claude only, never under Private.
3. List mismatches with tier first, since an L1 mismatch matters more than 40 L3 ones.
4. Report counts: matched, changed, missing. Do not rewrite the manifest.

Born from: empty-regions. Lens: pilot. Parents: memory-unreferenced-brain-file, coupled-change-memory.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.
