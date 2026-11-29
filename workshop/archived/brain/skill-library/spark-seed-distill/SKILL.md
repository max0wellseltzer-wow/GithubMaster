---
name: spark-seed-distill
description: Distills a long protocol text to a seed of about 1 KB that keeps its gates and its refusals. Use this whenever a long prompt is too heavy to carry and a short form is wanted.
---

# spark-seed-distill

1. Copy the long text to the scratch folder and list its gates, refusals and outputs.
2. Run squash with a budget near 1000 bytes and read which sentences it lost.
3. Rewrite by hand so every gate and refusal survives, then check size with `wc -c`.
4. Mark the seed a hypothesis until it is tested against the full edition.

Parents: squash (keep highest-weight words, show losses) x metaphor-to-algorithm (reduce to the plain algorithm) x LOADOUT

Status: Method only: not yet tested on this project.
