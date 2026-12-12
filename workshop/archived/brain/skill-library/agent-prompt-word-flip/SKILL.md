---
name: agent-prompt-word-flip
description: Flips single words in an agent prompt and sees which flips change its behavior. Use this whenever Max wants to know which lines of an agent prompt matter.
---

# agent-prompt-word-flip

1. Choose the five lines that give a limit or a format.
2. Produce a variant of each with one word flipped, such as never to always, in a temp copy.
3. Run the agent on one task per variant.
4. Report which flips changed the output; a flip with no change marks a line that may be dead.

Parents: blast-radius-mutation (judge a surviving change by what it allows) x symmetry-variants (swap and flip each sentence) x REFEREE

Status: Method only: not yet tested on this project.
