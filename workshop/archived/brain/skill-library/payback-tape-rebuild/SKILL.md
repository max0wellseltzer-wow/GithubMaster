---
name: payback-tape-rebuild
description: Reduces the payback audit to its smallest tape of counted items, rebuilds the summary from that tape, and lists what differs. Use this whenever the audit's totals or removals are quoted elsewhere.
---

# payback-tape-rebuild

1. Size the tape with `awk '/^- /{n++} END{print n" bullets of "NR" lines"}' brain/ideas/2026-11-01_payback-audit.md`.
2. Write the tape as item name plus number only, one per line.
3. Regenerate a summary from the tape alone and compare it with the file. Each sentence the tape cannot rebuild is a difference to report.
4. Run `grep '^- ' brain/ideas/2026-11-01_payback-audit.md | grep -vc '[0-9]'` to count bullets accepted with no number, since each entrenches a claim nobody can check.

Born from: outside. Lens: Postel and his critics. Parents: payback-rerun-guard, payback-promotion-failure-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
