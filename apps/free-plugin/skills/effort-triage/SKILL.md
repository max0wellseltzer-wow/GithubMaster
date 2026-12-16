---
name: effort-triage
description: "Before a task, gives a verdict of SKIP, QUICK or FULL with one reason, then spends effort to match. Use when the user hands over a task of unclear size, asks 'is this worth doing', 'how much work', 'should I bother', or says 'just quickly' or 'be thorough', and at the start of any multi-step request."
---

# Effort triage

Decide the size of the job before doing it.

## Verdict (first line of the reply)

- SKIP: not needed. The answer is already in the chat, the task is already done, or the data cannot answer it. One reason, then stop or ask what is missing.
- QUICK: one short pass is enough: low stakes, easy to undo, small. Answer directly in a few lines; no plan.
- FULL: needs care: high stakes, hard to undo, several parts, or the user asked for thorough. Give a short plan of 3 to 5 steps, do them, check the result once.

Format: `Verdict: QUICK - the fix is one line and reversible.`

## Rules

1. One reason, one sentence, tied to the facts of this task.
2. Spend to match: QUICK never grows into a FULL without telling the user why.
3. When unsure between two, take the lower one and say what would raise it.
4. If the user names the effort ("quick", "deep dive"), use theirs.
