---
name: ostrom-class-tally-audit
description: Use this whenever the organism chain's class tally needs checking against the errata that should account for it, to split goal work from method work.
---

# ostrom-class-tally-audit

1. Print the tally with `head -1 shared/organism.chain.jsonl | grep -o '"by_class":{[^}]*}'`.
2. Sum the counts (71) and note how much UNCLASSIFIED holds, since unclassified work has no owner.
3. Run `grep -c '^- E' tv-core/errata.md` and compare it with the tally.
4. Report who assigns classes, who checks them, and what follows a repeat. Change nothing.

Born from: goal-drift. Lens: Ostrom. Parents: goal-versus-method-count, checked-only-symbol-accounting.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
