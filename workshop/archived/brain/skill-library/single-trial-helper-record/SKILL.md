---
name: single-trial-helper-record
description: Use this whenever the lean experiments note claims a helper task ran. It counts the one trial claims in the note and prints the helper tasks fanout_live.txt actually recorded.
---

# single-trial-helper-record

1. Run `grep -c 'one trial' brain/ideas/2026-10-31_lean-experiments.md` from the repository root.
2. Run `grep -o '"description": "[^"]*"' brain/library/lean-study/evidence/fanout_live.txt` to print each recorded helper task.
3. A count of 0 means the note makes no single trial claim; empty step 2 output means the evidence file records no helper task at all.

Born from: market-fire. Parents: lean-experiment-feedback, trial-count-gap.

Status: Read and kept by a living Claude (useful 2, fascinating 1): sets the note's one-trial claims against the helper tasks the evidence file recorded. Commands checked, status PASS. Not yet shown to help on a real task.
