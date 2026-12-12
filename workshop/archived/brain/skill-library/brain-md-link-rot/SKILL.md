---
name: brain-md-link-rot
description: Check relative links in brain markdown files for missing targets. Use this whenever Max asks if brain links work.
---

# brain-md-link-rot

1. Grep -o on brain/*.md for (path.md) and `path` forms.
2. Resolve each from the file's folder and from the repo root.
3. Print unresolved links by file.

Parents: doc-truth (what is shown still matches) x extractor-coverage (what the pattern skipped) x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
