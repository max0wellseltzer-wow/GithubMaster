---
name: refusal-rows-survival
description: Treats rows of LEARNING_LIMITS_2026-10-22.md as a population and counts which refusals no tv-harvest errata entry ever touched. Use this whenever a will-not-learn row is called useless.
---

# refusal-rows-survival

1. List refusal rows with `grep -n -i -e 'will not' -e "can't" skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md | cut -c1-100`.
2. Count the tested population with `grep -c '^- E' tv-harvest/errata.md`.
3. Report refusal rows no entry touches, since untouched rows survive by never being used, and state what each protects. Report only.

Born from: evo. Lens: Zhuangzi's useless tree. Parents: record-row-append, feed-harvest.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
