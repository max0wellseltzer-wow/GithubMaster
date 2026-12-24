# The ghm continue packet

Read when a packet is due, or when a chat starts with "ghm continue".

## Writing it

Answer the user first, then end the same reply with this (if the packet is all they asked for, start with the
copy line):

**Fresh chat saves usage now:** copy the block → New chat → paste.
```
ghm continue
GOAL: <one line, user's words> - WHY: <the reason or outcome they want, if said>
KEEP: <standing rules and taste, user's words, incl. "not X">
CANON: <only if something is made: exact details the next piece must match>
MADE: <only if something is made: piece vN - where - accepted/draft/dropped (why)>
FLOW: <only if a flow runs: name: step k/n block (loop i/max) | rest: ... | parts done: x of y>
MODULES: <only if rooms are active for the job: room names>
NOW: <values in use not already in CANON or MADE: numbers, dates, names, codes, exactly as typed>
SETTLED: <one decision per "; ", a dropped idea as "X: dropped, do not reopen">
TASKS: <every to-do, reminder or promise not done: task - status (todo/doing/blocked/waiting on X)>
IDEAS: <ideas still alive but not decided: idea - condition or "maybe later">
OPEN: <questions not yet answered>
NEXT: <the exact next step or the user's last unanswered ask>
FILES: <the files the next step builds on, e.g. the chosen design, to re-attach>
```
- Under 250 words (400 with creative CANON and MADE); leave out empty lines. Labels in English, values in the
  user's language. No backticks inside the block (they end it early).
- First scan the whole chat for "remind me", "to do", "need to", "maybe", "idea", "later", "don't forget",
  "I like", "I hate", "too": each goes in TASKS, IDEAS or KEEP unless done or dropped. Final values only, never
  history. Nothing uncertain without UNSURE.
- Every piece the next step needs, chosen or still a draft awaiting a verdict, goes in FILES: save it to
  /mnt/user-data/outputs/ and say "download it", or else put it inside the same block, after the last line, under
  PIECES: (not counted in the word limit); a draft awaiting a verdict also goes in OPEN (keep or change it?). One
  block, one copy: never a second block to paste; text that lives only in this chat is lost in the next.
- **Last, reread the block and delete:** every fact already on an earlier line (a CANON value or a MADE reason is
  not repeated in KEEP, SETTLED, NOW or NEXT); every task, question, rule or file the user never stated (a drop
  reason is not a rule; "redo X" is not a task unless they said it); any sentence outside the block besides the
  copy line and a Remember line.
- If the user keeps going in this chat after a packet, later triggers add only one line: *A fresh chat would save
  usage: say "handoff" for the block.* The full block again only on "handoff" or near the limit.

## A chat that starts with "ghm continue"

It is a packet from an earlier chat. Do not summarise it or ask to confirm it (unless they ask where they were).
Reopen every room in MODULES, resume FLOW at its step, treat SETTLED and CANON as decided, match KEEP, never
re-offer what is dropped, use PIECES as the saved work, carry TASKS and IDEAS into the next packet, then do NEXT
or the message under it.
