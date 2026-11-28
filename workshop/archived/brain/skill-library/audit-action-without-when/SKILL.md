---
name: audit-action-without-when
description: Finds action bullets in the payback audit that say what to remove but not when, so each can be rewritten with a trigger and a check. Use this whenever the audit is used to decide cuts.
---

# audit-action-without-when

1. The default answer, a savings ranking, is banned.
2. Run `grep -E '^- ' brain/ideas/2026-11-01_payback-audit.md | grep -iE 'remove|cut|delete|disable' | grep -vcE '20[0-9]{2}-|this week|today|next|after|before'` to count action bullets with no time.
3. For each hit, write who acts, what exactly, and the trigger, then name a command that shows it done.
4. Report only. The audit stays read-only.

Born from: register. Lens: Mimamsa. Parents: payback-audit-tail-gap, payback-removal-control.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
