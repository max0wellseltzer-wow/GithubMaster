---
name: rtk-rewrite-audit
description: Runs commands raw and rewritten (rtk) and flags changed exit codes or cut output. Use before trusting a rewriting hook, after upgrading it, or when a command failed only under the hook.
---

# Rewrite audit

A rewriting hook edits shell commands before they run, to cut their output. A rewrite that changes the exit code
or drops the lines you needed breaks work silently. This audit runs a list of commands both ways and shows where they differ.

## Cost

No model is used. Each command runs twice in a throwaway copy of a small fixture repo. Keep the case list to
read-only commands.

## Steps

1. Check the rewriter is on the PATH: `command -v rtk`. If missing, say so and stop.
2. Make a scratch run folder, with the fixture next to it (the audit script reads `../fixtures`):
   ```bash
   S=$(mktemp -d)/run && mkdir -p "$S" && ln -s {{GHM}}/workshop/research/2026-11-25_harness-stacking/fixtures "$(dirname "$S")/fixtures"
   ```
3. Write the commands to audit, one per line, into `$S/rtkcases.txt`. Use read-only commands such as
   `git status`, `ls`, `cat README.md`, `python -m pytest -q`, `git log -3`.
4. Run the audit:
   ```bash
   python3 -B {{GHM}}/workshop/research/2026-11-25_harness-stacking/kit/rtkcheck.py "$S"
   ```
5. Read each line. Format: raw length, arrow, rewritten length, `EXIT!` if the exit codes differ, then the command
   and what it became. Lines with `RAW:` and `RTK:` show the first 150 characters of each side.
6. A command that shows `EXIT!`, or whose rewritten output is under 30 percent of the raw output, needs a look:
   run it by hand and see what was lost.
7. Report. Do not change the rewriter; name the command and let the user decide.

## Report

```
CASES:    <n> (<kept unchanged> kept, <rewritten> rewritten)
EXIT!:    <command> (raw <code>, rewritten <code>), or none
CUT:      <command>: <raw chars> -> <rewritten chars>, lost: <what>, or none
```

## Rules

- The audit runs the commands for real in the copy. Never put a write command in the case list.
- A short rewritten output is not a fault if the lost lines were noise. Say which lines were lost.

## When

Check whether a command rewriter (such as the rtk hook) changes a shell command's result, by running each command both raw and rewritten in a throwaway fixture repo and flagging changed exit codes or cut output. Use before trusting a rewriting hook, after upgrading it, or when a command failed only under the hook.
