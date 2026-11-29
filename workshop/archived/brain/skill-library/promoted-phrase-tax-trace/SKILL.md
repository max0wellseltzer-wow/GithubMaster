---
name: promoted-phrase-tax-trace
description: Reads one handoff slowly to find the phrase that was promoted, then looks in tv-harvest/progress.txt for what it cost. Use this whenever a handoff claim has moved into working practice and nobody has checked what it left unpaid.
---

# promoted-phrase-tax-trace

1. Run `grep -c -i promot brain/handoffs/*.md | grep -v ':0$' | head -5` to find handoffs that mention promotion.
2. Read the top file twice. On the second pass copy the one phrase that stops you. That is the promoted claim.
3. Grep that phrase in tv-harvest/progress.txt. Absent means unpaid. Present means quote the dated line as the cost.
4. Use the tax definition in harnesses/harden/generative-promotion-tax.md. Report only.

Born from: promotion-tax. Lens: Lectio divina. Parents: branch-harvester, peer-handoff.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
