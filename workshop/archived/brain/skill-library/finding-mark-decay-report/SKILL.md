---
name: finding-mark-decay-report
description: Use this whenever the corpus findings sit unread. It treats each numbered finding as a mark that fades unless the folder shows recent touches, and reports daily which marks have faded.
---

# finding-mark-decay-report

1. List the marks with `grep -n '^[0-9]*\. ' brain/ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md | cut -c1-80`.
2. Run `find brain/ideas/2026-11-01_primordial-soup -name '*.md' -mtime -2` to see what was reinforced lately.
3. Call a mark faded if nothing in the folder mentions it within three days. Report the faded list as the daily practice.
4. Never edit the findings or the manifest. The send decision stays with Max.

Born from: register. Lens: Yoga darshana. Parents: escape-velocity, numbers-pass.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
