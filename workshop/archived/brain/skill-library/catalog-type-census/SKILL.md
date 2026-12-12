---
name: catalog-type-census
description: Counts item types in the first 3000 catalog rows to show how much of the library is audio or video from archive.org rather than text. Use this whenever the catalog is cited as a reading source.
---

# catalog-type-census

1. Run `head -3000 brain/library/catalog.jsonl | grep -o '"type": "[a-z]*"' | sort | uniq -c`.
2. The surprise is that the first row is a radio broadcast and the last is a 1947 film, in a file of 81669 rows and 45 MB.
3. Ask what share is text, and whether score or summary separates it. Say that this is only the head sample, not the whole file.
4. Report the counts and the question the counts raise.

Born from: birth-by-use. Lens: Leonardo's saper vedere. Parents: catalog-admission-gaps, catalog-empty-field-share.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
