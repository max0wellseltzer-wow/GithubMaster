---
name: note-reads-shapes-footprint
description: Compares the byte size of note_reads.json with tv-shapes records and checks whether any recorded read touched tv-shapes. Use this whenever the question is what a reader can skip.
---

# note-reads-shapes-footprint

1. Run `wc -c brain/note_reads.json tv-shapes/tests.json tv-shapes/progress.txt; grep -c 'tv-shapes' brain/note_reads.json`.
2. A count of 0 means the read record never saw the folder, so the next reader is forced to start from nothing.
3. Name the largest file as the one to read less, so room is left for the other.
4. Research only. Report and change nothing.

Born from: market-fire. Lens: Tzimtzum. Parents: once-read-notes-review, note-reads-finding-aid.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
