---
name: architecture-ledger-name-census
description: Counts how often each tv- project name appears in the primordial soup ledger against ARCHITECTURE.md. Use this whenever you want to see which projects the soup actually touches without checking them one by one.
---

# architecture-ledger-name-census

1. Obvious skill, banned here: audit every ledger object against the project roster by hand-matching names.
2. Cage: the skill may not type a project name. Names come only from the text of the two files, so the ledger leads and ARCHITECTURE.md supplies counts.
3. Run `grep -o 'tv-[a-z]*' brain/ideas/2026-11-01_primordial-soup/ledger.jsonl ARCHITECTURE.md | sort | uniq -c | sort -rn | head -20`.
4. Report names seen in one file and absent from the other. Do not edit either file.

Born from: cagewright. Lens: Wu wei. Parents: ledger-row-shape-census, ledger-fate-by-track.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
