---
name: savings-evidence-status
description: Lists every dated line in the savings notes with whether it was measured, since this folder sits outside the rule-edit lock. Use this whenever a savings figure is about to be reused or a newer figure replaces an older one.
---

# savings-evidence-status

1. Run `awk '/^- 20/ {print substr($0,3,10), ($0 ~ /measured/ ? "measured" : "unmeasured")}' brain/savings/savings.md` to list each dated line with its evidence status.
2. Check each commit hash in parentheses with git show -s to see whether it exists in history.
3. Note that the header says the rule-edit lock does not cover this folder, so no outside guard checks these numbers.
4. Print the older figure beside any newer one for the same saving, so the revision stays visible. Report only.

Born from: birth-by-use. Lens: Kintsugi. Parents: superposition, rule-edit-gate.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
