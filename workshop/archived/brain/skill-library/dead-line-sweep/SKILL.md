---
name: dead-line-sweep
description: Delete each line of standing text in turn - an agent prompt, skill, or hook message - and score it, to find lines that do nothing and cost tokens every time. Use when trimming prompts with evidence.
---

# dead-line-sweep

1. Build an exam for the text's real job with `prompt-exam`.
2. `exam.py mutate DIR ARM dev`.
3. List lines whose loss changes nothing as candidates only. Then run `joint-deletion-check`.
4. Safety and rule text stays unless Max approves its removal, whatever the score says.

Parents: Mutation testing x token board

Status: Method only: not yet tested on this project.
