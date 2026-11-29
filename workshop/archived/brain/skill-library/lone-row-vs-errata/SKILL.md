---
name: lone-row-vs-errata
description: Use this whenever a Colosseum results table looks uniformly clean, to find the one row that breaks pattern and check it against tv-lens errata.
---

# lone-row-vs-errata

1. Run `awk -F'|' '$3+0!=$4+0 || $5+0>0 {print $2,$3,$4,$5}' brain/ideas/2026-10-31_prompt-colosseum/results.md` to print rows that break the pattern.
2. Count error classes with `grep -o '^- E[0-9]* \[[A-Z]*\]' tv-lens/errata.md | cut -d' ' -f3 | sort | uniq -c`.
3. Grep errata for the odd row's name and quote any entry that refutes a silent assumption of the table, such as runs being isolated (see E24).

Born from: counterweight. Lens: Parable of the lost sheep (Luke 15). Parents: crispr-errata-immunity, colosseum-created-and-solved.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
