---
name: sleep-root-halt-count
description: Counts sleep roots against unlanded forward sessions instead of narrating them. Use this whenever a recap of brain/_sleep or tv-forward is requested.
---

# sleep-root-halt-count

1. Ban the obvious recap of brain/_sleep/roots.tsv. The cage allows only counts and file names.
2. Run `awk -F'\t' '!/^#/{n++; i+=$5} END{print n" roots, "i" items"}' brain/_sleep/roots.tsv; grep -c "not landed" tv-forward/progress.txt`.
3. Check with ls brain/_sleep that each review name in column six exists. A missing file is the first defect.
4. Report the two counts and who could have stopped the line there. Change nothing.

Born from: cagewright. Lens: Andon cord. Parents: subsumes-matrix-over-sleep-roots, roots-review-file-exists.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
