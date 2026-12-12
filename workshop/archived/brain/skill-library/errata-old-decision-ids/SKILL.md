---
name: errata-old-decision-ids
description: Counts errata citations that still use the old cloud-draft decision numbers. Use this whenever tv-lab/errata.md is cross-checked against MASTERFILE.md decision ids.
---

# errata-old-decision-ids

1. Ban the obvious skill, a general summary of MASTERFILE.md. The cage is one rule, old plus 23 equals new.
2. Run `grep -oh 'D[0-9][0-9]*' tv-lab/errata.md | sort -u | awk '{n=substr($0,2)+0; if(n>=69&&n<=129) c++} END{print c+0" cited ids in the old D69-D129 range"}'`.
3. Name each flagged id with its errata line. A wrong id costs one lookup, so the loss is capped.

Born from: cagewright. Lens: Convexity. Parents: cross-cutting-check, numbers-pass.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

2026-11-05 (cloud): not run, subject absent in that checkout; still unjudged (HARVEST_2026-11-05.md).
