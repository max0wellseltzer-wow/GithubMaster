---
name: snapshot-same-or-changed
description: Compares catalog_hash and content_sha256 across the snapshot chain to show which standpoint calls a snapshot unchanged. Use this whenever the catalog is called the same between snapshots.
---

# snapshot-same-or-changed

1. Run `grep -oE '"(catalog_hash|content_sha256)":"[0-9a-f]{12}' tv-lens/data/snapshots.chain.jsonl | cut -d'"' -f2,4 | sort | uniq -c`.
2. If one catalog_hash prefix sits against many content_sha256 prefixes, that is the surprise, since bytes fell from 164412 in the first line to 128102 in the last.
3. Say which standpoint each field serves, catalog identity or payload, and whose "unchanged" holds.
4. Never call a snapshot unchanged without naming the field. Report only.

Born from: birth-by-use. Lens: Zhuangzi perspectivism. Parents: content-store, loadout-change-watch.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.
