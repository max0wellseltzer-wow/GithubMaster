---
name: decisions-without-verbatim
description: Use this whenever you ask whose say-so a DECISIONS.md entry rests on, since rows record a date and a quote but not who else was affected.
---

# decisions-without-verbatim

1. Run `grep '^| D[0-9]' DECISIONS.md | grep -v -i 'verbatim' | cut -d'|' -f2` to print ids lacking Max's verbatim words.
2. Run `grep -c '^| D[0-9]' DECISIONS.md` for the total row count.
3. For each listed id, note the missing field, affected parties or their agreement, and report. Edit nothing.

Born from: negative-space. Lens: Territory-based knowing. Parents: bid-ask-trade, question-not-ruling.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
