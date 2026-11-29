---
name: idea-offspring-citation-check
description: Finds which brain files cite the idea reproduction note, since it records no offspring. Use this whenever asking whether an experimental brain idea actually led anywhere.
---

# idea-offspring-citation-check

1. State the gap: brain/ideas/2026-10-27_how-ideas-reproduce.md, a 21-line note, names no descendant ideas and no dates for any reproduction.
2. Run `grep -l "how-ideas-reproduce" brain/ideas/*.md | sort` from the repo root. It lists the idea files that cite the note. The narrower folder scope avoids the earlier timeout.
3. Ask why five times, from no offspring recorded back to the routine being Max's call in CONTEXT.md. Answer each from a file or mark it unknown.
4. Name one branch the chain skipped and report only.

Born from: negative-space. Lens: Five Whys. Parents: citogenesis-check, lane-resurrection.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
