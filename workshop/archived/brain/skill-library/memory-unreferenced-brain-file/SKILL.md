---
name: memory-unreferenced-brain-file
description: List files in brain that no other brain file or script mentions by name. Use this whenever Max asks which files are orphans.
---

# memory-unreferenced-brain-file

1. List top-level brain files and folders.
2. Grep the rest of brain, plans and .claude for each basename.
3. Print those with zero mentions, noting the map in brain/CLAUDE.md counts as a mention.

Parents: linkage-map (coupling) x write-only-log (files nothing reads) x P2 grep before accusing

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
