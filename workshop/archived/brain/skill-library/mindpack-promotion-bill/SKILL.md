---
name: mindpack-promotion-bill
description: Use this whenever mindpack/README.md describes something as done. It lists what the README promotes and shows from plans/PLAN.md what that promotion cost or left unpaid, and which commitments contradict it.
---

# mindpack-promotion-bill

1. List the scripts the README names with `grep -o "[a-z_]*\.py" mindpack/README.md | sort -u`.
2. Search the plan for open items with `grep -n "mindpack" plans/PLAN.md | grep -i "kill" | cut -c1-140 | head -10`.
3. For each promoted item, state the cost or unpaid part the plan shows.
4. Name one PLAN commitment that contradicts the README definition, and report it without editing either file.

Born from: promotion-tax. Lens: Socratic elenchus. Parents: promoted-phrase-tax-trace, promoted-decision-test-cost.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status EMPTY. Not yet shown to help on a real task.
