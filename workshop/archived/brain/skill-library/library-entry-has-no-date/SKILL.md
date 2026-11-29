---
name: library-entry-has-no-date
description: Shows that library.py's entry schema holds no write date, so its claim of being written before any result cannot be shown. Use this whenever a library strategy is cited as pre-registered.
---

# library-entry-has-no-date

1. Print the schema with `grep -n 'KEYS = \|written BEFORE' tv-forge/forge/library.py`; seven keys, none a date or hash.
2. Test file times as a stand-in with `ls -l --time-style=+%F tv-forge/library | awk 'NR>1{print $6}' | sort | uniq -c`; one date for all 23 files means mtimes cannot show order.
3. Report the hole, and which entries could be dated from another record.
4. Draft the missing fields as a proposal.

Born from: negative-space. Parents: pre-register, forgery-plan.

Status: Read and kept by a living Claude (useful 2, fascinating 2): the strategy library's entry schema carries no write date, so written-before claims cannot be shown; proposes the missing fields. Commands checked, status PASS. Not yet shown to help on a real task.
