---
name: panel-setting-origin-audit
description: Lists panel settings that may contradict the rules, with the decision that put each there, and proposes no removal. Use this whenever a setting such as G18 silent is questioned.
---

# panel-setting-origin-audit

1. Run `grep -oiE '.{0,60}(silent|D165).{0,60}' tv-lens/progress.txt | head -n 8` to see the settings and decision text.
2. For each candidate, find its D number in the same file, such as D67 to D75 or D165, and quote the stated reason.
3. Report the setting, the rule it contradicts and the reason it was added. Removal stays with Max.

Born from: operation. Lens: Chesterton's fence. Parents: rules-binding-audit, retire-a-rule.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
