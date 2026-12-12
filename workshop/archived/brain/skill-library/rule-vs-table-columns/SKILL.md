---
name: rule-vs-table-columns
description: Reads a file's own rule for how an entry is written and checks whether its table header carries a column for each named part. Use this whenever a register promises a field its rows never show.
---

# rule-vs-table-columns

1. Run `grep -n -i -A2 'how an entry gets written' GRAVEYARD.md; grep -n '^| idea' GRAVEYARD.md`.
2. List each part the rule names (idea, verdict, numbers with receipt, death, lesson) and mark it present or absent in the header.
3. Zero absent parts means the rule and the table agree. Each absent part is a promise no row can keep; report it to Max, edit nothing.

Born from: birth-by-use. Lens: Darwin's golden rule. Parents: graveyard-shuffle-null, graveyard-number-census.

Status: Method judged by a living Claude (session_012R3CnbBysR87cJLVKjk7Xs (living Claude, cloud), 2026-11-05; useful 2, fascinating 2; Max spot-checks a sample). Its commands ran, status PASS. Not yet shown to help on a real task.
