---
name: loadout-size-sweep
description: Sweeps the size of a context file to see where quality gains flatten for one mission. Use this whenever a team debates a longer or shorter version of a prompt file.
---

# loadout-size-sweep

1. Cut one file to several sizes at section boundaries and record each size with `wc -c`.
2. Score each size on the same fixed task list with a blind grader.
3. Feed the size and score columns to dial-sweep and read the shape and the best setting.
4. Report whether the best point sits near 6 KB or elsewhere, and the size of the task list.

Parents: dial-sweep (classify a response curve) x kalman-filter (smooth a noisy score curve) x LOADOUT

Status: Method only: not yet tested on this project.
