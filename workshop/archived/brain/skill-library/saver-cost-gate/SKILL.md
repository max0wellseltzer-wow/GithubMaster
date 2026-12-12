---
name: saver-cost-gate
description: Compares the byte cost of mindpack files with the line-43 rule that a saver is built only if it will likely cost less. Use this whenever a new saver or packet is proposed.
---

# saver-cost-gate

1. Measure with `wc -c mindpack/README.md mindpack/packets/*.md`.
2. Read the rule with `sed -n 43p brain/ideas/2026-10-27_token-economy-from-videos.md`.
3. Read README at four levels, plain sense, hint, applied use, hidden cost. Write one line each.
4. Estimate a cold start's reading cost as a labelled guess. Report "build" only if the packet is smaller, else "do not build".

Born from: wish. Lens: PaRDeS. Parents: card-truth-check, rule-text-locator.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
