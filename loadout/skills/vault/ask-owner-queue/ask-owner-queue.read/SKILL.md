---
name: ask-owner-queue-read
description: "Reads the owner's parked questions: open or answered, and what changes. Use when a session starts, or asked 'what is waiting on Max' or 'did he answer'. Reads only."
---

# Owner queue (read)

A question parked for the owner is only useful when the next session reads what he said. This lists the open ones and the
new answers, and names what each answer unblocks.

## Steps

1. Find the vault folder with the queue. Ask the user for it if you do not know it.
2. List the queue:
   `python3 -B {{GHM}}/loadout/skills/vault/ask-owner-queue/owner_queue.py list <vault>`
3. For each answered question, say what it changes in the work: the next step it unblocks.
4. For each open question, say what you are doing meanwhile, in one line.
5. Report in the shape below.

## Shape

```
OPEN <n>:     <date> <note>: <question>
ANSWERED <n>: <note>: <question> -> <answer>   unblocks: <step>
```

## Rules

- Show the owner's answer word for word. Do not reword it.
- Do not decide an open question, even if one option looks obvious.
- Do not edit the `answer:` line of any note.

## When

Read the owner's waiting questions from the notes vault - which are still open, and which he has answered since the last session - and say what each answer changes. Use at the start of a session, or when someone asks "what is waiting on Max" or "did he answer". Reads only; never fills an answer in.
