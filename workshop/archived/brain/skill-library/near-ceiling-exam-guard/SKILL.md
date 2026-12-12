---
name: near-ceiling-exam-guard
description: Detects an exam on which everything scores near the top and so cannot rank anything. Use this whenever scores bunch at the maximum.
---

# near-ceiling-exam-guard

1. Read the score list from the exam results file, such as brain/ideas/2026-10-31_prompt-colosseum/results.md.
2. Compute the share of arms within one case of the top.
3. If most are, label the exam non-ranking and say what harder cases are needed.
4. Do not publish a ranking from it.

Parents: dial-sweep (classify shape and plateaus) x triangle-taste (can anything tell these apart) x GRADES

Status: Method only: not yet tested on this project.
