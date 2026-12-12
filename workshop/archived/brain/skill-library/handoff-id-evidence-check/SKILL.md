---
name: handoff-id-evidence-check
description: Checks every D-number the primordial soup handoff cites against tv-forge/progress.txt and prints hit counts. Use this whenever a handoff leans on decisions it does not restate.
---

# handoff-id-evidence-check

1. The easier related problem comes first: verify ids before judging the larger claims.
2. Run `python -c "import re;h=open('brain/handoffs/2026-11-01_0256_db02b806.md',encoding='utf-8').read();p=open('tv-forge/progress.txt',encoding='utf-8').read();i=sorted(set(re.findall(r'\bD\d+\b',h)));print(len(i),[(d,p.count(d)) for d in i])"`.
3. An id with count 0 is an assumption the forge log does not support. List it as unverified.
4. Report evidence only and edit neither file.

Born from: counterweight. Lens: Pólya. Parents: numbers-pass, forge-decisions-without-reasons.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
