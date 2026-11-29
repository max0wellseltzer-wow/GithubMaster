---
name: rot-watch-runbook-from-classes
description: Drafts a runbook for tools/rot_watch.py from the class counts in shared/organism.chain.jsonl, where 27 of 71 are UNCLASSIFIED. Use this whenever rot_watch output needs a reader's procedure.
---

# rot-watch-runbook-from-classes

1. Run `grep -o '"[A-Z-]*":[0-9]*' shared/organism.chain.jsonl | awk -F: '{gsub(/"/,"",$1);print $2,$1;s+=$2} END{print s,"TOTAL"}' | sort -rn`.
2. Run `head -n 30 tools/rot_watch.py` and note its arguments and outputs before anyone runs it.
3. Give each class one runbook line naming the competing pull and the check that settles it, and give UNCLASSIFIED a rule for when it must be split.
4. Report the runbook only, never edit the script or the chain.

Born from: empty-job. Lens: Alexander's pattern language. Parents: ostrom-class-tally-audit, organism-unclassified-crucible.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
