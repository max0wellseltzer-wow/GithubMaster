---
name: output-trimmer-setup-install
description: Sets up the output trimmer so long output arrives as head, tail and a file path. Use when the owner asks to cut long shell output, after the check shows it is not set up. Edits settings.
---

# Output trimmer (install)

Installs a PostToolUse hook on the shell tool that keeps long output out of the session. It changes what the
session reads, never what runs. It edits the repo's settings, so the owner decides first.

## Steps

1. Run `output-trimmer-setup-check` and keep its report.
2. Ask the owner: "Copy the trimmer into `<repo>/.claude/hooks/` and add one PostToolUse hook for the shell to
   `.claude/settings.json`? Long outputs will show head, tail and a path." Wait for a yes.
3. Install:
   ```bash
   python3 -B {{GHM}}/loadout/kits/shrink/trim/trim.pointer/install.py <repo>
   ```
4. Check it:
   ```bash
   python3 -S -B <repo>/.claude/hooks/trim_pointer.py --selftest
   ```
5. Tell the owner how the output is read after this change:
   - the session sees the head, the tail, and a path to the full output;
   - it reads the path by line range (see `outline-read`), with a search for a word if needed;
   - it does not run the command again to see the middle.
6. Removing it means editing `.claude/settings.json`. Ask first.

## Report

```
INSTALLED: <repo>/.claude/settings.json (PostToolUse, shell)
script:    <repo>/.claude/hooks/trim_pointer.py
selftest:  ok | <fault>
reading:   head, tail, path; read the path by line range
```

## Rules

- Install only with the owner's yes.
- Do not change the commands a session runs. The hook changes what is shown, not what runs.

## When

Set up the shell output trimmer in a repo, so long command output reaches the session as head, tail and a file path, and show how to read the full text it points to. Use when the owner asks to cut long shell output, after output-trimmer-setup-check shows it is not set up. Edits the repo's settings.
