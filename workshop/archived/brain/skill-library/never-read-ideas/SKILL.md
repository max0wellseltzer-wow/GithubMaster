---
name: never-read-ideas
description: Lists the files in brain/ideas that never appear as a key in brain/note_reads.json, so they can be reread on purpose. Use this whenever Max asks that nothing be forgotten or that old ideas be looked at again.
---

# never-read-ideas

1. List ideas with `ls C:/Autotrade/brain/ideas > <scratch>/ideas.txt`.
2. For each name, run `grep -c -F "<name>" C:/Autotrade/brain/note_reads.json`. A zero means no recorded read.
3. Sort the never-read files by date prefix, oldest first, and show the first line of each.
4. Give Max the list as his "reread" queue. Keep the files as they are.

Born from: max-wish. Lens: pilot. Parents: note-reads-key-resolver, git-deleted-note-recovery-list.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.
