---
name: fetch-failure-date-gap
description: Finds that the lean-study GUIDE records failed fetches but not when they failed or how often, and prints the gap. Use this whenever a reading list mixes read and unreadable sources and you must know which still hold.
---

# fetch-failure-date-gap

1. Run `awk '/HTTPError/{e++} /HTTPError/ && /20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]/{d++} END{print e+0, d+0}' brain/library/lean-study/GUIDE.md` to get failed lines and how many carry a date.
2. If the second number is lower, the guide never records fetch date, retry count or fallback source.
3. Reordering lines must leave the URL set and each status fixed. Check with `grep -o "https\?://[^ ]*" brain/library/lean-study/GUIDE.md | sort -u | wc -l`.
4. Print a proposed row of url, status, date, retries for Max. Do not edit the guide.

Born from: negative-space. Lens: Noether. Parents: lean-guide-read-vs-failed-tax, lean-guide-cold-return-price.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
