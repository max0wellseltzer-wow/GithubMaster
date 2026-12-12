---
name: noise-floor-run
description: Run the same arm twice on the same cases to see how much verdicts change by chance, before believing a small gap. Use when two options differ by a few cases.
---

# noise-floor-run

1. Exam calls resume by hash, so add a harmless run tag to the prompt to force new calls.
2. Count verdicts that flip between runs.
3. Any gap smaller than this is noise, however it is labeled.

Parents: Colosseum's one-run-per-case limit x wind tunnels

Status: Method only: not yet tested on this project.
