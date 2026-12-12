---
name: claim-grade-inheritance
description: Assign S0 to S3 grades to claims and let each derived claim inherit its weakest input. Use this whenever Max asks how solid a chain of results is.
---

# claim-grade-inheritance

1. Write each claim's own grade by the evidence in hand: proof, two-route numerics, pattern with a decider, or speculation.
2. Add deps and run `python ../protocol-kit/scripts/pk.py grade CLAIMS.json`.
3. Read the effective grades and list claims where the effective grade is lower than the claimed grade.
4. Report the downgrades and the weakest input behind each.

Parents: goalpost-lock (fixed table of thresholds) x ratchet (a value only moves one way) x GRADES weakest input

Status: Method using protocol-kit's commands; not yet tested on this project.
