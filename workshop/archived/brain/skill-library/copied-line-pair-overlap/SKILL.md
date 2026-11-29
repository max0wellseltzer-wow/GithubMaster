---
name: copied-line-pair-overlap
description: Compares overlapping line pairs of the open-tasks note with the mess note to find where a copied item diverged. Use this whenever the same task may be restated differently.
---

# copied-line-pair-overlap

1. Run `awk 'FNR==1{f++} FNR>1&&f==1{a[p"|"$0]=1} FNR>1&&f==2&&((p"|"$0) in a){n++} {p=$0} END{print n+0}' brain/ideas/2026-10-31_open-tasks.md brain/ideas/2026-11-01_what-caused-the-mess.md`.
2. Zero shared pairs means no copy. The chant is then only an analogy here, so stop.
3. Otherwise grep -n "ROOT CAUSE" in both and compare from each note's position.

Born from: mechanism. Lens: Zhuangzi perspectivism. Parents: gated-divergence, restart-copy-in-brain.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
