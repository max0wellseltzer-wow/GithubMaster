---
name: lineage-reverse-link-check
description: For each entry of brain/_lineage.md, checks from the parent's side whether the parent mentions the child, since the file only records links in one direction. Use this whenever you rely on a lineage line to find what descended from a note.
---

# lineage-reverse-link-check

1. List the entries with `grep -n "budded from\|born from\|bred from" brain/_lineage.md`. It prints each dated line with its backticked child and parent paths, so extract both from those lines.
2. For each parent that is a file or folder inside brain, run `grep -rl -F` with the child name on the parent path, using the real names from step 1.
3. Print entry date, child, parent, and reverse link found yes or no.
4. List entries with no reverse link as candidates for one added sentence in the parent. Never edit the lineage file.

Born from: lens-verbalized. Lens: pilot. Parents: lineage-ledger, note-lineage-trace.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
