---
name: shared-middle-term-finder
description: Use this whenever two memory files may be linked by a term neither cites, to surface shared middle terms from tv-forward progress notes.
---

# shared-middle-term-finder

1. List dotted identifiers in the progress notes by frequency with `grep -oE '\b[a-z_]+\.[a-z_]+\b' tv-forward/progress.txt | sort | uniq -c | sort -rn | head`, and take a top term such as outcome.score.
2. List the brain files holding that term, limited to small markdown files so the search finishes, with `find brain -type f -name '*.md' -size -500k -exec grep -lF 'outcome.score' {} + | head -20`.
3. For each file pair returned, grep each file's name inside the other. Pairs with no citation either way are candidates. Report only.

Born from: outside. Lens: Christ's parable form. Parents: citogenesis-check, forward-line-length-first.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
