---
name: lean-experiments-contradiction-prompt
description: Builds an audit-first prompt from the counted lean experiments, pairing each with what it improved and what it worsened. Use this whenever the next experiment is about to be picked from memory of the list.
---

# lean-experiments-contradiction-prompt

1. Count entries in brain/ideas/2026-10-31_lean-experiments.md with Select-String on its bullet lines and put the count first in the prompt.
2. Audit each entry against its stated result. Flag any that cite no outcome or are marked out of date, like the settings line about opus.
3. Write "improved X, worsened Y" for each surviving entry.
4. Append the ask to propose one change that keeps X without Y. Mark the output a draft for Max.

Born from: register. Lens: TRIZ. Parents: list-position-bias, controlled-fire.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Not yet run on real work.
