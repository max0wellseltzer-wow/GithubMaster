---
name: shutdown-ritual-read
description: Read the newest end-of-session stub of this checkout - what the last session left done, open and next. Use at the start of a session that continues earlier work, or when asked where the last session stopped. Reads only.
---

# Shutdown ritual (read)

A session that ended with a stub left its open work and next step in the checkout's git folder. This reads the newest
stub, so the new session starts where the old one stopped, without a cold search.

## Steps

1. List the stubs of this checkout, newest first. The folder is in the git folder:
   ```bash
   ls -t "$(git rev-parse --absolute-git-dir)/ghm-shutdown" | head -5
   ```
   If the folder is missing, there are no stubs: say so and stop.
2. Read the newest one, in full (it is short):
   ```bash
   cat "$(git rev-parse --absolute-git-dir)/ghm-shutdown/$(ls -t "$(git rev-parse --absolute-git-dir)/ghm-shutdown" | head -1)"
   ```
3. Check the stub's facts against git before acting on them: the branch, the commits, and the uncommitted files.
4. Give the report in this shape:

```
SHUTDOWN (read)
stub:    <file name, and its date>
done:    <RESULT line>
open:    <OPEN and Not done lines>
next:    <Next line>
now:     <what git says is still true: branch, changed files>
```

## Rules

- Read only. Never delete a stub here; the script keeps the newest ten.
- A stub is a record of the last end, not a plan. Ask the user before acting on an old `Next` line.
