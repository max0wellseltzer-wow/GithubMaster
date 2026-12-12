---
name: brier-book
description: Keep a ledger of probability forecasts, score them with Brier, and show calibration by bucket. Use when Claude or Max makes predictions about experiments, markets or projects.
---

# brier-book

`python -I -B scripts/brier.py add BOOK.jsonl "question" 0.7`, `resolve BOOK.jsonl ID 1`, `score BOOK.jsonl`, `selftest`.
Always forecasting 50% scores 0.25 here (one-sided form). Add forecasts before results exist; `add` stamps the time.

Parents: Good Judgment Project x living_prompts seals. Source: https://goodjudgment.com/wp-content/uploads/2021/10/Superforecasters-A-Decade-of-Stochastic-Dominance.pdf

Status: Tool: its selftest passes; its usefulness here is not yet measured.
