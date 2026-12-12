---
name: findings-asof-gap
description: Use this whenever FOR_MAX_corpus_findings.md is read after a later session, since it records no as-of stamp, so files changed after it are unmarked.
---

# findings-asof-gap

1. List newer files with `find brain/ideas/2026-11-01_primordial-soup -type f -newer brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md`.
2. Count numbered findings with `grep -c '^[0-9]*\. ' brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md`. None carries a status or the corpus version it describes.
3. Report these gaps to Max as a list.
4. A second run prints the same list unless files changed. Write nothing.

Born from: negative-space. Lens: Idempotence. Parents: agent-run-record-gap, forward-asof-versus-bar-close.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
