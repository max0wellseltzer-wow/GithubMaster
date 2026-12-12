---
name: prompt-exam
description: Test, compare, cut or breed a prompt, agent prompt or skill wording against a hidden answer key instead of judging it by eye. Finds which lines do nothing and which version really wins. Use when deciding between prompt wordings or before trusting a "better" prompt.
---

# prompt-exam

Born from `brain/ideas/2026-10-31_prompt-colosseum`, where it caught a 18/18 prompt that had only learned to approve more.

## Steps
1. Make a folder with `exam.json`, `cases.json`, `arms.json` (formats: first lines of `scripts/exam.py`). Always include a
   `control` arm with no extra lines. Commit the folder before the first scored call.
2. Split cases: `dev` for choosing and breeding, a second split for one honest look.
3. `python -I -B scripts/exam.py run DIR dev all`, then `report DIR`. One Haiku call costs about $0.001 and takes 30-70 s on this PC.
4. `mutate DIR ARM dev` shows the lines that do nothing. `evolve DIR ARM 2 dev` breeds. Set `danger` and `danger_cost` when one
   error is far worse than the others, or breeding will buy accuracy with it.
5. **Punish the win.** Read what the winner changed. Write new cases that make that way of winning fail, then score it there.
   Every turn of this loop needs unseen cases, or it only memorizes.
6. Report no winner unless it beats control after correcting for the number of arms. Name who wrote the key.

## Traps
- Check the control doesn't already have what you are testing. Colosseum's "permission to fail" test failed this way.
- A near-ceiling exam can't separate prompts. Look at where the errors fall before believing the top row.
- `EXAM_MIN_FREE_MB=700` waits for free RAM before each call. `exam.py selftest` needs no model.
