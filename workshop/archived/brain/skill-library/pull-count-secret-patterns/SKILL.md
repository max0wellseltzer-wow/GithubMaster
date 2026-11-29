---
name: pull-count-secret-patterns
description: Follows the pull between the mindpack README exclusion rule and the tv-shapes ignore file to one count of token or secret patterns, labelled by how each fact is known. Use this whenever two folders claim the same exclusion.
---

# pull-count-secret-patterns

1. Run `grep -c -i "token\|secret" mindpack/README.md tv-shapes/.gitignore` to count pattern lines in each file.
2. Label each count as perception, the README rule as testimony, and any match across the two files as comparison. Mark any claim that tv-shapes is protected as inference.
3. Stop after this one count, or after reading tv-shapes/.gitignore once. Report if the second file has zero hits.

Born from: bounded-fascination. Lens: Nyaya pramanas. Parents: citogenesis-check, rule-conflict.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
