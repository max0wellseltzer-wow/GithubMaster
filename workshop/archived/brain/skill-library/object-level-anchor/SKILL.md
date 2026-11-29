---
name: object-level-anchor
description: Pin the session goal as one object-level sentence about the code or data and not about the method. Use this whenever a session starts with a vague goal such as improve the process.
---

# object-level-anchor

1. Write the goal as a sentence about a thing that can be wrong, such as `parse_dates returns UTC for all rows`.
2. Run `pk.py anchor LOG "goal"`.
3. If it refuses a method-shaped goal, rewrite it.
4. Check the anchor at every long step.

Parents: fission (split the workload) x beginner-steps (concrete steps) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
