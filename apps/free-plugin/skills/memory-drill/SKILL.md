---
name: memory-drill
description: "Tests a memory, summary or handoff note by giving it alone to a restart quiz of real tasks and planted-fact questions, scoring right / unknown / wrong and listing each gap. Use when the user says 'is my summary enough', 'test my handoff', 'will a new chat pick this up'."
---

# Memory drill

A note is good only if a fresh chat given just that note can restart the work. In one real drill the verdict was "PARTLY ENOUGH to restart work"; in two cases the summary named a stale next step while the full context agreed on a different one.

## Steps

1. Ask for the note (memory text, summary, handoff). Treat it as the ONLY source from now on for the drill.
2. Write about 7 real restart tasks from the work (examples: "what is the next action", "where is file X", "which option was chosen and why"). Include 4 planted facts: exact details taken from the real work (a number, a name, a date, a decision) that the note should hold.
3. Answer each question using the note only. Mark each:
   - RIGHT: the note gives it, and it matches the user's real answer.
   - UNKNOWN: the note does not say. Honest, but a gap.
   - WRONG: the note says something that contradicts the real answer (worse than unknown).
4. Ask the user for the true answer to each, or compare with the full chat if it is in this chat.
5. Compare the note's next action with the true next action. A stale next step is the most costly failure.
6. Report:

```
DRILL: right <n> unknown <n> wrong <n> (of <n>)
NEXT ACTION: note says <...> | true <...> | MATCH / STALE
GAPS: <each UNKNOWN or WRONG question and the line to add or fix>
VERDICT: ENOUGH / PARTLY ENOUGH / NOT ENOUGH
```

## Rules

- Each unanswerable task is a gap; give the exact sentence to add.
- With few planted facts, one lost fact is a big share of the score; say so.
- After the user fixes the note, rerun with new questions.
