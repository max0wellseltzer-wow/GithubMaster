---
name: skill-twins
description: Find pairs of skills whose descriptions share many rare words, which are candidates for one lead skill. Use when the finder keeps showing near-identical results; merges nothing.
---

# skill-twins

`python -I -B scripts/twins.py [LIBRARY] [MIN=0.45] [TOP=25]`. Sharing words isn't sharing a job: read both before proposing anything.

Parents: skill-overlap-map x finder's rare-word weighting

Status: Tool: its selftest passes; its usefulness here is not yet measured.
