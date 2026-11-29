---
name: technique-trigger-audit
description: Reads each technique in CONTEXT_TECHNIQUES.md as an instruction, extracting what to do and when, and builds the missing check for a frozen wrong frame. Use this whenever a plan is read in pieces or handed to a new instance.
---

# technique-trigger-audit

1. Run `awk '/^\|/{r++; if ($0 ~ /when|if |after|before|every/) t++} END{print r" rows, "t" name a trigger"}' plans/CONTEXT_TECHNIQUES.md`.
2. For each row, write the action and the moment it applies in one line. Mark rows with no moment.
3. Write the anti-crystallization check. At each handoff, state the plan's frame in one sentence and name one fact that would break it.
4. Mark which rows would let a wrong frame pass unchanged. Report only; the file stays as is.

Born from: operation. Lens: Mimamsa. Parents: extractor-coverage, plan-card-fold.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
