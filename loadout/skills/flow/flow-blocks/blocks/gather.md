---
name: gather
kind: check
does: Build the work list a loop will walk: one `- [ ]` line per item from the source named by `from=`.
in: goal
out: inventory.md
cost: 1
---
Goal: {goal}. Source: `{from}`.

Read the source (a file, a command's output, a search) and write {dir}/inventory.md: one `- [ ] ` line per item,
each with where it came from (file:line, PR number, command). Oldest first unless the step line says `order=`.
Leave out what is plainly not this session's (waits on the owner, held by another session's claim) in a second
list `## Not mine` with the reason. Cap: the 12 most valuable when there are more; say how many were left.
The note: how many items, and the first one.
