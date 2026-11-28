---
name: mindpack-provenance-hole-check
description: Use this whenever a saved-instance README is used to revive an assistant instance. It checks whether the README records who agreed to each saved instance and when, and drafts missing record lines without writing to the file.
---

# mindpack-provenance-hole-check

1. List the instance headings with `grep -n '^#' mindpack/README.md | head -20`.
2. Run `grep -n -i -E 'agree|consent|approv|owner|date|2026' mindpack/README.md` to find any provenance field.
3. If no owner or agreement field appears for an instance, print a draft line with name, owner, agreement date and revival date, and leave the README unchanged.

Born from: negative-space. Lens: Territory-based knowing. Parents: prove-the-read, graveyard-revival-terms.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
