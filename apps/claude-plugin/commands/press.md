---
description: Press one button and a whole GithubMaster process runs, here or on your other machine
argument-hint: [name] [--on pc|cloud] | inbox
allowed-tools: Bash(ghm:*)
---
Run `ghm press $ARGUMENTS`. With no name it lists the buttons: show them in plain words and ask which one.
Then do what its last lines say until it prints `BATON DONE`:
- `YOURS <step>`: do that one step with the skill it names, then `ghm baton say <word> "what you saw"`.
- `KEEP`: commit the named files and push, then press the same button again.
- `HAND OVER to you`: ask the user its question. Keep it with `ghm baton hold`; never answer for them.
- `BROKE`: mend the cause, then press the same button again.
A press with `--on` runs when a session on that machine runs `ghm press inbox`: tell the user so.
