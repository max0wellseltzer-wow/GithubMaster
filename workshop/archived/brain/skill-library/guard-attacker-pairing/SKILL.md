---
name: guard-attacker-pairing
description: Pairs each tv-guard decision with an attacker, counts rounds survived, and finds the removal that changes no tally. Use this whenever a guard check is added.
---

# guard-attacker-pairing

1. Run `grep -o "D[0-9][0-9]*" tv-guard/progress.txt | sort -u | wc -l` for decisions recorded.
2. Pair each with a named attacker, such as the fuzz in D191, and record rounds survived.
3. Name the one removal after which no attacker tally changes. Read only, no orders are placed.

Born from: outside. Lens: Taleb's via negativa. Parents: blast-radius-mutation, conserve-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
