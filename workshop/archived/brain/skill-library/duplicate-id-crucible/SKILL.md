---
name: duplicate-id-crucible
description: Runs a crucible on the append-only claims of the decisions log and tv-lens errata. Use this whenever either log may have been rewritten.
---

# duplicate-id-crucible

1. Claims: DECISIONS.md says "append-only: a changed decision gets a NEW entry"; tv-lens/errata.md says "append-only: every mistake found".
2. Run `grep -ohE '^(\| D|- E)[0-9]+' DECISIONS.md tv-lens/errata.md | sort | uniq -d`.
3. Empty output keeps both claims and is a full success. A few ids restrict them to the other ids. Many discard them. Grade S0 to S3.
4. Note separately what facts, risks and process the output supports. Report only.

Born from: crucible. Lens: Six Hats. Parents: record-row-append, errata-class-falsifier.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
