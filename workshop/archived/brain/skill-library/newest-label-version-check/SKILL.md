---
name: newest-label-version-check
description: Use this whenever brain/CONTEXT.md calls a file newest while a version sits in its name, to find which other labels will go stale at the next snapshot.
---

# newest-label-version-check

1. Run `grep -n -i -E "newest|v[0-9]+|snapshot" brain/CONTEXT.md | cut -c1-200` to see every label and version.
2. State the surprise, that a file called newest stays pinned at v4 until snapshot.ps1 picks by version.
3. Ask why five times down that chain, then write the skipped branch, which is every other name that says latest.
4. List each such label with its line number. Report only.

Born from: birth-by-use. Lens: Five Whys. Parents: iteration-finder, context-leverage-rungs.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
