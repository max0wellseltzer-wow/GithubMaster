---
name: decision-menu
description: "Formats open choices as blocks (meaning, what you do, NOW/LATER/DONE, default) ending in one reply line the user can type. Use when the user says 'what do I need to decide', 'which can I do now', 'explain my options', or a reply has 3+ pending decisions."
---

# Decision menu

Explaining each choice is not enough: the user also needs to know which can be done today, and a single line to answer them all. The shape that worked took three messages; this makes it the first.

## Format

One block per item:

```
2. <short name>
   Meaning: <one plain sentence, no jargon>
   You do: <the exact reply to type, or the click and where>
   When: NOW | LATER (when, and why not now) | DONE (evidence)
   Default: <what you recommend if no preference>
```

Items only the user can do start with `👉 YOU:`.

## Rules

- Meaning is at most 2 sentences. Write for someone new to the topic.
- LATER needs a reason. DONE needs evidence. Every non-DONE item needs a Default.
- A "You do" that says run or paste a command must also say where (which app, which window).
- Put NOW items first. Drop items already DONE unless asked; keep one line for them.
- End with exactly one line: `Reply now: "<one line that answers every NOW item>"`, for example `Reply now: "A, skip the second, 2.5"`.
- The user can tick items off with "done 2", "done 1,2" or "done all". On such a reply, move those items to DONE and reprint only the open ones plus the new reply line.
