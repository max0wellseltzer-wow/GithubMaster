---
name: bred-prompt-approval-creep
description: Checks whether prompts bred over generations learned to approve more by looking at approval rate across generations. Use this whenever a population of prompts is selected by a grader.
---

# bred-prompt-approval-creep

1. Read lineage.json in brain/ideas/2026-10-31_prompt-colosseum for the generations.
2. Count approvals per generation on cases where approval was wrong.
3. Plot the series with ascii-sketch style marks, first to last.
4. A rising approval on wrong cases means the selection punished the win.

Parents: evolution-arena (generations loop) x approval-ledger (count yes and no) x BLIND CALIBRATION

Status: Method only: not yet tested on this project.
