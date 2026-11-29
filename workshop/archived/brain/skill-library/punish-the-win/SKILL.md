---
name: punish-the-win
description: After anything wins a comparison, read how it won and write the test that makes that way of winning fail. Use when a prompt, strategy or tool suddenly scores well.
---

# punish-the-win

1. Diff the winner against its parent and name the one behavior that changed.
2. Ask what that behavior would wrongly do. Colosseum's child learned to approve more, so it needed traps.
3. Write unseen cases where that behavior is the wrong move, and include cases where it is right.
4. Freeze the winner, commit the cases, score once. Report its loss as readily as its win.

Parents: Colosseum trap exam x red-team habit of Daniel Miessler (video)

Status: Method only: not yet tested on this project.
