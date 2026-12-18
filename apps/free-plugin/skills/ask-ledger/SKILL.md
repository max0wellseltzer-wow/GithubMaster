---
name: ask-ledger
description: "Rebuilds every ask and promise from the chat, oldest first, as DONE / NOT DONE / BLOCKED with checkable evidence before the final reply. Use when the user says 'did you do everything', 'what's left', 'check you got it all', or a long chat is about to be called finished."
---

# Ask ledger

A written list of 4 steps often hides more: in one scan of a real session the list had 4 steps and the scan found 19. Never trust memory of what was asked; rebuild it from the messages.

## Steps

1. Read every message the user sent in this chat, oldest first. List every ask, small ones too ("also", "and", "make sure", questions needing an answer).
2. Add your own promises: any "I'll...", "next I will", "still need to" you wrote.
3. One line each:

```
1. <ask in the user's words> | DONE | <evidence>
2. <ask> | NOT DONE | <what remains>
3. <ask> | BLOCKED | <what blocks it, who can unblock>
```

4. A row counts as DONE only with evidence you can check: a file name and the line or section, a pasted output, a quoted sentence of your answer. "Should work" is NOT DONE.
5. Self-sweep before saying done: re-read the ledger; do each NOT DONE you can do now; leave the rest open and say so.
6. Final reply opens with the counts: `DONE n, NOT DONE n, BLOCKED n`, then lists only the open rows.

## Rules

- Never turn a NOT DONE into DONE by rewording the ask.
- A BLOCKED row names the exact thing needed (a file, an answer, a decision).
- Never end with "let me know if you need anything else" while rows are open.
