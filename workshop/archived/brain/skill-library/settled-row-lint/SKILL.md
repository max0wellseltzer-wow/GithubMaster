---
name: settled-row-lint
description: Use this whenever brain/_sleep/settled.tsv gains a row, to test the Letta block idea honestly. At 273 bytes most of it is analogy.
---

# settled-row-lint

1. `awk -F'\t' '!/^#/{print NF, length($0), $1}' brain/_sleep/settled.tsv` prints field count, length and id per row.
2. `cut -f1 brain/_sleep/settled.tsv | sort | uniq -d` names repeated ids, the only real overwrite signal.
3. Owner exists only inside the note text, so check each note starts with a name.
4. Say that size caps and read-only flags need no check here.

Born from: mechanism. Lens: Turing's replacement. Parents: settled-trigger-appeared, review-items-settled.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
