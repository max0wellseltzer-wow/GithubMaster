---
name: errata-reason-fence-reader
description: Use this whenever brain/ideas/2026-11-02_idea-decisions.md rows marked DROP should be tied to the reasons logged in tv-desk/errata.md. It bans the keep or drop verdict list.
---

# errata-reason-fence-reader

1. Name the banned skill: a re-judged list of decisions. Do not produce it.
2. Run `grep -o -E "\[[A-Za-z-]+\]" tv-desk/errata.md | sort | uniq -c | sort -rn`. The header's [class] is one hit.
3. For each DROP row, quote the errata line that gives a reason. If none exists, print "no reason on file".
4. Show counts of DROP rows with and without a reason. Change nothing.

Born from: cagewright. Lens: Chesterton's fence. Parents: idea-verdict-hole, decisions-symbiote-pass.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
