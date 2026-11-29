---
name: note-reads-key-validity
description: Check that every key in note_reads.json names a path or glob that still matches something. Use this whenever read counts are cited for a note that may have moved.
---

# note-reads-key-validity

1. Load keys from brain/note_reads.json.
2. For each key run a glob match under brain/ with git ls-files or python pathlib.
3. Report keys with zero matches, such as archived or renamed notes.
4. State that a dead key still holds real past counts and should be flagged, not deleted.

Born from: round-one. Lens: pilot. Parents: note-reads-key-resolver, card-truth-check.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.
