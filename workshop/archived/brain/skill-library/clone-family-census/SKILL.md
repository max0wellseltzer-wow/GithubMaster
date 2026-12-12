---
name: clone-family-census
description: Use this whenever tv-core/progress.txt needs its repeated line shapes counted as clones, mutations and eggs, plus a rehearsal of what survives its loss.
---

# clone-family-census

1. Run `sed 's/^D[0-9]*: //' tv-core/progress.txt | awk '{print $1,$2,$3}' | sort | uniq -c | sort -rn | head -8` to list families by shared first three words.
2. A clone is identical text after the ID is stripped, a mutation is the same family with a different tail, an egg is a line naming a later D number.
3. Count each, citing lines.
4. If the file were lost, list which families exist nowhere else and what to rebuild first.

Born from: wish. Lens: Premeditatio malorum. Parents: progress-retire-candidates, blast-radius-mutation.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
