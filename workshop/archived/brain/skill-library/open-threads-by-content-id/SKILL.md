---
name: open-threads-by-content-id
description: Use this whenever a handoff checklist is closed and unfinished rows must be carried forward. It gives each open row an ID from its own words and counts rows that share one.
---

# open-threads-by-content-id

1. Run `python -c "import re,hashlib as H;r=[re.sub(r'\W','',' '.join(re.sub(r'^\d+\. \[ \] ','',l).lower().split()[:6])) for l in open('brain/ideas/2026-11-01_remaining.md',encoding='utf-8') if re.match(r'\d+\. \[ \]',l)];i=[H.sha1(x.encode()).hexdigest()[:8] for x in r];print(len(i),'open',len(set(i)),'distinct',i[:3])"`.
2. Report open rows against distinct IDs; the gap is duplicates.
3. For each open row, check the line for a RESULT clause saying it was dropped.

Born from: unpursued-registry. Parents: spore-handoff, forward-asof-versus-bar-close.

Status: Read and kept by a living Claude (useful 2, fascinating 1): content-derived ids for open checklist rows, so duplicates show as a count; reusable on any handoff list. Commands checked, status PASS. Not yet shown to help on a real task.
