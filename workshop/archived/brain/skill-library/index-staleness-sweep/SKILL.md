---
name: index-staleness-sweep
description: Compares brain/ideas/INDEX.md with the notes actually on disk. Use this whenever the index may have missed or kept notes.
---

# index-staleness-sweep

1. List files in brain/ideas and the filenames mentioned in INDEX.md.
2. Report files absent from the index and index lines whose file is gone.
3. Run brain/index_notes.py and diff its output with the committed index.
4. File the corrections as a proposal; do not rewrite the index in place.

Parents: skills-index (generated catalog to compare) x map-vs-territory (claim against measure) x P2 grep the corpus

Status: Method only: not yet tested on this project.
