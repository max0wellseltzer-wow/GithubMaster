---
name: refusal-digest-unseen
description: Lists guard refusals since the owner's last message. Use when a session was refused several times, the owner asks 'what got blocked', or a session starts after hitting guards. Reads only.
---

# Refusal digest (unseen)

Every guard tells the session when it refuses, but the owner sees none of it. The guards write each refusal
to a ledger in the repo's git folder. The owner's own hook shows him the unseen lines before his next message.
This digest shows the same unseen lines on request, so the session can report them in plain words.

## Steps

1. Run it on the repo the session worked in:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/refusal-digest/refusal_digest.py <repo> --since-message
   ```
2. Read the first line: how many refusals, and out of how many in the ledger.
3. Read the grouped lines. Each is `by: what` with a count where it repeated.
4. Report to the owner in this shape:
   ```
   REFUSALS SINCE YOUR LAST MESSAGE: <count> of <total>
   <by>: <what>  (x<times>)
   what it means: <one line per group, in plain words>
   ```

## Rules

- The script marks nothing as shown: the owner's own hook does that. Running this does not clear his list.
- No ledger (the repo has no git folder, or no guard has refused) is an answer, not an error. Say "no refusals".
- A refusal is not a mistake by the session. Say what was stopped and why the guard said so.
- Do not change the guard, its settings or its ledger from here.

## When

List the refusals the guards made since the owner's last message, so he learns what the session was stopped from doing before he sends the next one. Use when a session was refused several times, when the owner asks "what got blocked", or at the start of a session that hit guards. Reads the ledger only and marks nothing as shown.
