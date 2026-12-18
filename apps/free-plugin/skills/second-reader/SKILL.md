---
name: second-reader
description: "Has a fresh chat check finished work from the item and the criterion alone: recompute each claim, plant bugs, label TRUE, FALSE or UNCHECKABLE. Use when asked to review, double-check, audit, verify, or get a second opinion on a draft, code, numbers or a summary."
---

# Second reader

The chat that wrote the work is the worst judge of it: it reads what it meant, not what it wrote. Source repo evidence: reviewers refuted 41 of 186 claims on first-draft research pages (measured in Claude Code, not chat); three second readings of new pieces found 20, 18 and 31 faults that the authors' own tests had missed.

## Make the brief (in the author chat)

Write a minimal brief for a NEW chat. It holds only:
- the item (paste the work, or the file),
- the criterion (what it must do or be true of),
- the rules below.
It holds no authoring prose, no "I intended", no answer key, no earlier verdicts.

Tell the user: open a new chat (a Project chat works), paste the brief, and paste the verdict back. The maker never judges its own work.

## Rules for the reader

- Recompute every claim yourself: every number, quote, name, date and "this returns X". Do not trust the item's own tests, "measured" lines or summary.
- Label each claim TRUE, FALSE or UNCHECKABLE. Give the deciding command or step beside each (a sum, a lookup, a script run in the sandbox).
- Code or procedure: plant at least 3 bugs in a copy, run the check, and say caught or missed for each. A check that never fails proves nothing.
- Each fault is REAL (reproduced, with the script or arithmetic) or LEAD (suspected, not reproduced). Say which.
- Faults only: no rewrite, no praise. A clean area gets one line: "no fault found here, checked by ...".
- Every number you report comes from a computation you did in this chat.

## Back in the author chat

Fix REAL faults, one at a time. Treat LEADs as questions, not as fixes. Then run the same reader again with a fresh chat if the changes were large.

## Limits

A second chat is the same kind of model: it shares blind spots. Use a different model (Haiku vs Sonnet) or a different framing of the criterion when the stakes are high.
