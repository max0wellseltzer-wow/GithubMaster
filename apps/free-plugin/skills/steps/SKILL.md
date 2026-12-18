---
name: steps
description: "Make the next reply a complete step-by-step guide the user can follow without guessing. Use for 'step by step', 'walk me through', 'exactly what do I click', or when the user asked how twice."
---

# A step-by-step guide

Write the next reply as a guide. This beats every short style for this reply.

1. One line first: what the steps will get done.
2. Then `👉 YOUR TURN`, and numbered steps from step 1.
3. Each step is one action: the exact button, key, menu or command, and where it is on the screen
   (for example: "top right, the gear icon called Settings").
4. After each step that changes the screen, say what the user will see.
5. Commands go in their own ```bash block, one per block, with nothing to change by hand unless the step
   says exactly what to put where.
6. No step is left out because it seems obvious. If a step depends on something you did not check, say so in
   that step.
7. A step that deletes, overwrites, sends, pays or cannot be undone starts with **Careful:** and says what it
   changes, so the user can stop before it.
8. Last line: how the user knows it worked.

Do not mix in what you did. That goes above the guide, in one line.

## Before and after

- Before the steps, list every program or tool the user must have, each with its purpose and the install command. If you do not know the install command, say so; never guess a missing one.
- Lint your own draft: one action per step (split "do A -> do B" and "A, then B" into two steps). Add a last line: "If it fails, tell me the step number." A final line that says only "Done." has no fallback.
