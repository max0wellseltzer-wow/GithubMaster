---
name: ask-owner-queue-park
description: Parks a question only the owner can answer as a vault note. Use when a decision needs their judgement, money, a private fact or a ruling and they are away. Asks before writing.
---

# Owner queue (park)

Some questions must not be answered by a session: they need the owner's own choice. Parking the question as a note
keeps it visible, and the next session reads the answer when he gives it. Nothing is decided meanwhile.

## Steps

1. Write the question in one sentence, with the two or three options it turns on, and what you will do after each.
   Give your best guess as the default, so he can answer "yes" to it.
2. Pick a short title, three to six words, for example "Pick a database".
3. Plan the note without writing it:
   `python3 -B {{GHM}}/loadout/skills/vault/ask-owner-queue/owner_queue.py new <vault> "<title>" "<question>"`
4. Show the owner the planned path and text, and ask: "Park this question in <path>?" Wait for a yes.
5. After a yes, run the same command with `--write` at the end.
6. Until he answers, do not decide the question. Continue the work that does not depend on it.
7. Reply: `PARKED: <title> in <path>. Waiting on the owner.`

## Rules

- Only questions that need him. Do not park a question you can answer with a check.
- One question per note.
- Do not fill the `answer:` line yourself, even when his answer seems obvious from earlier words.
- Keep the question in plain words, with no codes.

## When

Park a question only the owner can answer as a note in the notes vault, so the next session finds it and waits instead of deciding for him. Use when a decision needs the owner's own judgement, money, a private fact, or a ruling on a rule, and he is away or the answer can wait. Asks before writing the note.
