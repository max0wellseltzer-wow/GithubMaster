---
name: output-trimmer-setup-check
description: Checks whether the shell output trimmer is set up and working, changing nothing. Use before setting it up, when long output floods a session, or asked 'is output trimming on here'.
---

# Output trimmer (check)

The trimmer keeps long shell output out of the session: the session sees the head, the tail and a file path.
This skill only looks. To set it up, use `output-trimmer-setup-install`.

## Steps

1. Run the script's own self test. It writes nothing into the repo:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/shrink/trim/trim.pointer/trim_pointer.py --selftest
   ```
   Expect a line that says ok. Any other line is a fault: copy it into the report.
2. Check whether the hook is in the repo's settings:
   ```bash
   grep -n trim_pointer <repo>/.claude/settings.json
   ```
   No match means it is not set up here.
3. If it is set up, check the copy in the repo is there: `ls <repo>/.claude/hooks/trim_pointer.py`.
4. Report whether it is set up, whether the self test passed, and what it would do with a long output: keep the
   head and the tail in the session and give the path of the full text.

## Report

```
TRIMMER:  set up | not set up
selftest: ok | <fault line>
effect:   long shell output -> head, tail, and a path to the full text
note:     <anything that stops it working here, or none>
```

## Rules

- Read only. No setting is changed by this check.
- When the trimmer is set up, a session reads the path it is given by line range (see `outline-read`); it does not
  run the command again.

## When

Check, without changing anything, whether the shell output trimmer is set up in a repo and whether it works, and how a long command output would reach the session. Use before setting up output trimming, when long command output floods a session, or when asked whether output trimming is on here.
