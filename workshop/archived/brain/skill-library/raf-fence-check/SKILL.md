---
name: raf-fence-check
description: Use this whenever an idea note names parts that supposedly sustain each other. It lists each named file, asks why it was put there, then checks RAF closure with memory as food.
---

# raf-fence-check

1. Count named parts with `grep -o -E "[A-Za-z0-9_./-]+\.(md|py|json|jsonl|tsv)" brain/ideas/2026-10-27_how-ideas-reproduce.md | sort | uniq -c | sort -rn`.
2. Label each part food (memory) or catalyst (helps run another), quoting its line.
3. Before calling a part dead weight, find why it was added, then test closure on the rest.
4. Report only.

Born from: outside. Lens: Chesterton's fence. Parents: blink-comparator, dead-lane-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
