---
name: handoff-packet
description: "Writes the shortest packet that lets a fresh chat carry on, when a chat gets long. Use for 'handoff', 'fresh chat', 'new chat', 'this chat is long'."
---

# handoff-packet

Every message re-sends the whole chat. A fresh chat that starts from a short packet is cheaper from then on.

## The packet: nothing else in the reply, under 180 words
```
CARRY ON: <goal in one line, user's words>
KEEP: <standing rules the user set, e.g. "Sam gets carsick: avoid >1h single-track">
NOW: <current values only: every number, date, name, code or reference still in use>
SETTLED: <decisions, incl. "no X", one line each, so the next chat never reopens them>
OPEN: <what is left, first item first>
NEXT: <the exact next step or the user's last unanswered ask>
FILES: <files to re-attach, only if the open work needs them>
```
- Current values only: when something changed ("2 nights" then "3 nights"), write the final value, never the
  history. Keep every reference code, date and figure exactly as typed.
- Leave out: greetings, recaps, drafts, explanations, options the user did not pick, anything finished and no
  longer referenced.
- Mark anything uncertain UNSURE. Write only what this chat shows.
- Then one line: "Start a new chat, paste this as your first message (attach FILES if any)."

## Receiving a packet
When a chat starts with a packet ("Continuing from an earlier chat" or CARRY ON:), do not repeat or summarise it.
Treat SETTLED as decided, then answer the user's message.
