---
name: regression-diff-question
description: Opens one bench question and shows each run with its transcript path. Use when one answer flipped or regressed, after regression-diff-arm names a question, or 'why does this question keep failing'. Reads only.
---

# Regression diff (question)

The arm view says what moved. This view says how each run went, so the cause can be read from the transcript.

## Cost

Reads `usage.txt` and the transcript files it names. No model is used.

## Steps

1. Use the question name exactly as the arm view printed it.
2. Run:
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py diff <sheet> <arm> --why "<question>"
   ```
3. For each run, read its verdict, its version (sha) and its transcript path.
4. Open the transcript of one WRONG run from the newer version and one RIGHT run from the older one. Read only the
   last part: the final answer and the checks that failed.
5. Write the cause in one plain sentence: what the wrong run did that the right run did not.
6. Pass that sentence to `settle-bets` or `level-pivot`, which decide what happens next.

## Report

```
QUESTION: <name>
RUNS:     <n> old (<right>/<n> right), <m> new (<right>/<m> right)
CAUSE:    <one plain sentence, from the transcript>
EVIDENCE: <transcript path and the line that shows it>
```

## Rules

- A grader fail can be the grader's fault. If the wrong run's answer looks right, check the grader before the piece.
- Do not paste whole transcripts into the report: quote one line.

## When

Open one bench question and show how each of its runs went, with the transcript path of each, to find out why a single answer flipped or regressed. Use after regression-diff-arm names a question, or when one question keeps failing and the cause is unknown. Reads only; no session starts.
