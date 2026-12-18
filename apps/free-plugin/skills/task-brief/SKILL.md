---
name: task-brief
description: "Turns a loose ramble into a fixed brief (Goal, Done when, Where, Don't, Then) using four questions. Use when the user says 'fix it', 'make it better', pastes a long rambling request, or asks to write a brief, prompt or task before starting."
---

# Task brief

A loose ask gets built as its first guess. Measured in Claude Code, not chat: briefs of 2k-10k characters averaged 346k tokens with fewer replies, while "fix it" cost 1.87M a time. Fix the brief first, then work.

## Steps

1. Read the ramble. Pull out what is already stated; do not ask what the user said.
2. Ask at most four questions, in ONE message, only for what is missing:
   - What is the one thing that must be true when this is finished?
   - What proves it (a test, a command and its output, a file, a number)?
   - Where does it live (which file, page, chapter, tab)?
   - What must not be touched or exceeded (limits, words, budget, style)?
3. Write the brief in this shape:

```
Goal: <one sentence, one thing>
Done when: <the check that proves it: a test, a command and its output, a file>
Where: <files / sections / places to work in>
Don't: <hard limits, quoted back in the user's own words and numbers>
Then: <what comes after, or "stop and report">
```

4. Park extras. Every other idea in the ramble goes under `Parked:` as one line each; none is worked on. One thing done well beats five half done.
5. Quote hard limits literally ("max 300 words", "no new libraries"). Never round or reword a number.
6. Show the brief and ask for one word: go / change. Start work only after that, unless the user said to proceed.

## Rules

- "Done when" must be checkable by someone else. "Looks good" is not a check.
- If two goals compete, ask which one comes first; park the other.
- Keep the brief under 15 lines.
