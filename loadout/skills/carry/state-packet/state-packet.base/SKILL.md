---
name: state-packet
description: "Prints where the work stands from git and the last transcript: task, files, branch, status, last test. Use after a /clear, picking up old work, or asked 'where do things stand'. Reads only."
---

# State packet

A session that starts cold explores again what the last one knew. The state packet is written by code, not by a
model, from the repo and the transcript. It is not a summary a model wrote, so it holds facts only. This prints it
as a new session would be given it.

## Steps

1. Print the packet for the repo, from its root:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/packet/packet.state/state_packet.py now .
   ```
2. Read it. The packet has the task as typed, every earlier message (a rule typed there still holds), what the last
   reply said, the edited files, the session's commits, the branch, git status, the diff size, and the last test run.
3. If it prints nothing, there is no packet yet: the packet hook writes one at the end of each reply, once it is installed. Say so.
4. Use the packet as the start of the work, and check any line that matters with git before acting on it.
5. Give the report in this shape:

```
STATE PACKET
task:    <the task as typed>
branch:  <branch>
edited:  <files, count>
status:  <clean | count of changed files>
test:    <last test run and its result, or none>
check:   <the line checked with git, and the result>
```

## Rules

- Read only. The packet is written by the hook, not by this skill.
- A packet line is a fact at the time it was written. Re-check any line that matters before acting on it.
- The packet is a start, not a plan. Do not treat it as an order from the user.

## When

Print where the work stands, written from git and the last session transcript - the task as last typed, the files edited, the branch, the status and the last test. Use after a /clear, at the start of a session that picks up old work, or when the user asks where things stand. Reads only.
