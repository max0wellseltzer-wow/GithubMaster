---
name: checked-rows-are-not-tombstones
description: Use this whenever someone reads a checked row in ACTIONS.jsonl as proof that nothing was retired, since it only marks a look and gives no reason for removing anything.
---

# checked-rows-are-not-tombstones

1. Count rows per kind with `awk -F'"kind"' '{split($2,a,"\""); c[a[2]]++} END{for(k in c) print k, c[k]}' data/stocks/ACTIONS.jsonl | sort`.
2. A checked row has an empty date and value 0.0, so it hides no older value and has no retired-because field. Tombstones are only an analogy here, so say so in the report.
3. Name the assumed link, that a later checked row means earlier dividend rows for the symbol are still current. Compare utc values for one symbol before accepting it. Report only.

Born from: mechanism. Lens: Mycorrhizal networks (contested). Parents: tests-json-registrar, action-licence.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
