---
name: score-history-writer
description: Improve a prompt by giving a writer the past candidates and their scores, then asking for better ones. Use when simple rewriting has stalled and you have an exam.
---

# score-history-writer

1. Keep a table of candidate and score.
2. Ask for several new candidates that differ from all before.
3. Score on the search set, and only the final one on a test set. Published OPRO runs use many rounds; here, cap by cost.

Parents: OPRO x exam.py evolve. Source: https://tianpan.co/blog/2026/04/16/automated-prompt-optimization-dspy-mipro

Status: Method only: not yet tested on this project.
