---
name: no-rescue-edit
description: "Keeps the repair of a failed check separate from the failure, instead of editing the check until it passes. Use when a test, validation or review fails and the quick fix is to change the test, loosen the threshold or reword the criterion, or when the user says 'just make the test pass', 'adjust the test', 'the test is wrong'."
---

# No rescue edit

Do not edit the check so it passes. Keep the failure on record.

1. Keep the failing output exactly as it came, unchanged, in the reply.
2. Decide the cause. If the check itself is wrong, say why in plain words, with evidence.
3. Show the repair separately from the failure record: "Failure (unchanged)" then "Repair" with the change, labeled as such.
4. Have the original check rerun against the original target, to prove the old failure was real, then the repaired version against the repair. Ask the user to paste both results, or run them in the code sandbox if possible.

If the cause is in the code, fix the code and leave the check alone. If the check must change, the reason goes first and the change is a visible, separate step.
