---
name: errata-closure-gap
description: Finds what the errata log never records and drafts the missing lines in the reply. Use this whenever an append-only log names who decided and when but not how the fix was confirmed.
---

# errata-closure-gap

1. Run `grep -o '^- E[0-9]* ([0-9-]*' tv-guard/errata.md; grep -c -i -E 'verified|fixed|test' tv-guard/errata.md` to list entry ids, dates and confirmation words.
2. Each entry carries a date, session, model, decider and a tag such as [TRUST]. Check whether any states a closing date, the check that showed it, or whether the fault came back.
3. Pick the most important unrecorded case, likely E5 where decide() crashed.
4. Draft one line per entry in the reply only. Do not edit errata.md.

Born from: negative-space. Lens: Hamming. Parents: superposition, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
