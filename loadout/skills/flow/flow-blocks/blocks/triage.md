---
name: triage
kind: decide
does: One open item: do it now, ask the owner, or close it as stale, each with evidence.
in: inventory.md, last
out: triage.md
exits: do, ask, stale
cost: 1
---
Round {round}. The item: the one `pick-next` just took ({last}).

Check it against today's code before believing it: grep or graphify for what it names, `git log -S` for a fix.
- **stale**: already done, moot, or the thing it names is gone. Evidence: the commit, file:line or command output.
- **ask**: only the owner can decide it (money, a sealed path, a rule, a taste call). Write the question as a
  yes/no or a short pick with your recommended default.
- **do**: small, clear, yours, and testable in this session.
Append to {dir}/triage.md: the item, the exit, the evidence. The next blocks act only on **do**: when this
exit is ask or stale, finish each of them before the next `pick-next` with `done --note "skipped: <exit>"`.
