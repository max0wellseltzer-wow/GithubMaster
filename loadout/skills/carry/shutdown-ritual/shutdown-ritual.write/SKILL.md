---
name: shutdown-ritual-write
description: Write the end-of-session stub: what is done, the proof, what is not done, what waits, and the next step, saved in the checkout's git folder for the next start. Use at the end of a session, before a /clear, or when the user says to stop for now. Asks before it writes.
---

# Shutdown ritual (write)

Before stopping, write down what is open and the next step, then stop. The next session starts from the note, not
from a cold read. The stub holds facts read off git and the transcript, plus the session's own last block.

## Steps

1. Write the ritual block in your last reply, in this shape, with one line per heading:
   ```
   RESULT: <what is done>
   PROOF: <the test or command that shows it works>
   Not done: <what is left, or none>
   Waiting on: <who or what, or none>
   OPEN: <what is left, and whose it is>
   Next: <the first step for the next session>
   ```
   The stub reads the `OPEN`, `Next` and `Not done` lines from the last reply.
2. Show the user the stub's place and what it will hold. Ask: "Write the shutdown stub now? (yes or no)". Stop and wait for yes.
3. On yes, run it with the session's facts. Use the session id and transcript path you have; leave out what you do not have:
   ```bash
   echo '{"session_id": "<session id>", "transcript_path": "<transcript .jsonl>", "cwd": "<repo root>", "reason": "end"}' | python -S -B {{GHM}}/loadout/kits/remember/shutdown/shutdown.stub/shutdown_stub.py --end
   ```
4. Read the stub back from the folder `<git dir>/ghm-shutdown/` (newest file) and check the `OPEN` and `Next` lines came through.
5. Give the report in this shape:

```
SHUTDOWN (written)
stub:    <path>
done:    <RESULT line>
open:    <OPEN line>
next:    <Next line>
```

## Rules

- Ask before the write, every time.
- Facts only in the stub: no plan that was not agreed. Say what is not known.
- The stub keeps the newest 10 per checkout; older ones are removed by the script. Say so if the list is full.
