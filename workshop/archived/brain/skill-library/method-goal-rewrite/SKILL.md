---
name: method-goal-rewrite
description: Turns a goal that names a method into one that names the object being studied. Use this whenever a session goal reads like a to-do about tools or process.
---

# method-goal-rewrite

1. Parse the goal into verb, object and arguments, as read-as-code does.
2. If the object slot holds a tool, a skill or a process, ask what that process is supposed to act on.
3. Rewrite with that thing as object and test it with pk.py anchor, which refuses method-shaped goals.
4. Show Max both versions and let him choose.

Parents: read-as-code (clauses as statements) x machine-eye (flag vague words) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
