---
name: exam-confusion
description: Show a confusion table of what an exam's answers were against what they should have been, per arm. Use to see where errors pile up before reading any leaderboard.
---

# exam-confusion

`python -I -B scripts/confusion.py RESULTS.jsonl [ARM]`. Works on prompt-exam and Colosseum results.

Parents: ceiling-check x Colosseum's 31 of 37

Status: Tool: its selftest passes; its usefulness here is not yet measured.
