---
name: lineage-dates-lens-silence
description: Caged to dates only, it lists lineage days with no tv-lens session and days with both. The merged timeline is banned. Use this whenever the brain's history needs checking against build work.
---

# lineage-dates-lens-silence

1. Banned skill: a prose timeline merging both files. Print dates only, no sentences.
2. Run `python -c "import re;f=lambda p:set(re.findall(r'2026-\d\d-\d\d',open(p,encoding='utf-8',errors='replace').read()));a=f('brain/_lineage.md');b=f('tv-lens/progress.txt');print('lineage only',sorted(a-b));print('both',sorted(a&b))"`.
3. For each lineage-only date, ask what happened that no session line shows. Leave it as a question.

Born from: cagewright. Lens: Novelty search. Parents: branch-harvester, lineage-reverse-link-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
