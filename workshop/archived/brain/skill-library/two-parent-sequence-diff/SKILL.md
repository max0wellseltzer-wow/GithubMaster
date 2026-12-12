---
name: two-parent-sequence-diff
description: Compare two sequences from different corpus files term by term and report the first difference. Use this whenever Max thinks two files describe the same sequence.
---

# two-parent-sequence-diff

1. Generate both sequences from their own definitions with scripts.
2. Print terms side by side and mark the first index of difference.
3. Check whether the difference is an offset, a convention or a real change.
4. Report the cause before saying they are equal or different.

Parents: kruskal-count (follow chains until they merge) x exchange-places (swap attributes to find what matters) x S1 hunt the mismatch

Status: Method only: not yet tested on this project.
