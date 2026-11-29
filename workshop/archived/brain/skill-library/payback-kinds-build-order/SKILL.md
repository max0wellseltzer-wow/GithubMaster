---
name: payback-kinds-build-order
description: Use this whenever a removal or build list in brain/ideas/2026-11-01_payback-audit.md needs sorting into kinds and ordering so no item is handled twice. Reports the order in chat only.
---

# payback-kinds-build-order

1. Run `grep -n -i 'hook\|helper\|whisper\|\.ps1\|compact' brain/ideas/2026-11-01_payback-audit.md | cut -c1-140` from the repo root to list every line naming a hook, helper, whisper, script, or compact item.
2. Sort those items into irreducible kinds, such as hook or script, and note the property the audit gives each one, such as fire count or seconds per fire.
3. Order the pending items so each kind is handled in one pass, and no item already removed, such as the ruflo plugin hooks, is touched again.
4. Print the ordered list in chat only.

Born from: register. Lens: Vaisheshika. Parents: payback-rerun-guard, payback-audit-tail-gap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
