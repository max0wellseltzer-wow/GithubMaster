---
name: findings-path-gates
description: Use this whenever a findings note for Max is about to be relied on, since each backticked path it names must exist on disk and each finding must add something no other finding already says.
---

# findings-path-gates

1. Read brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md, its 12 numbered findings. Reduce each to its simplest form.
2. Ask what the simplest note still holds. Apply a VERIFY gate, where every backticked path must exist, and a NOVELTY gate, where a repeated finding is dropped.
3. Run from the repo root: `python -c "import re,os;t=open('brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md',encoding='utf-8').read();print([(p,os.path.exists(p)) for p in re.findall(r'\x60([^\x60]+)\x60',t)])"`
4. Report paths that do not exist and keep one real thing per wave. Do not edit the findings file.

Born from: register. Lens: Shannon's simplification. Parents: wardsmith, skill-maestro.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
