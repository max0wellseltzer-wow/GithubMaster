---
name: loop-detector-install
description: Installs a hook that refuses an edit putting a file back a third time. Use when a session has "looped on edits", or the owner asks for the edit-loop guard. Changes settings, so asks first.
---

# Loop detector (install)

This adds the edit-loop guard to a repo. Before and after each Edit, Write or MultiEdit it counts how many times
each file has held each content. An edit that would return a file a third time to a held content is refused once.

## Steps

1. Ask the owner first, in one line: "Install the edit-loop guard into <repo>? It adds hooks to
   .claude/settings.json and a file to .claude/hooks/." Wait for a yes.
2. Install it:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/loop/loop.cycle/install.py <repo>
   ```
   It is safe to run again, and it stacks on the other guards.
3. Check it: run `loop-detector-check` on the same repo. Its selftest must pass and the settings must show the hook.
4. Report in this shape:
   ```
   LOOP DETECTOR INSTALLED in <repo>
   hooks:  PreToolUse and PostToolUse on Edit, Write, MultiEdit
   check:  selftest PASS, wired yes
   works from: the next session
   ```

## Rules

- Do not install without the owner's yes. Do not edit the settings by hand.
- The detector keeps its counts in the system temp folder, one file per session. It writes nothing in the repo.

## When

Install the hook that refuses, once, an edit that would put a file back a third time into content it already held, so a session that goes in a circle is stopped. Use when a session has looped on edits, or the owner asks for the edit-loop guard. Changes the repo's settings, so ask the owner first.
