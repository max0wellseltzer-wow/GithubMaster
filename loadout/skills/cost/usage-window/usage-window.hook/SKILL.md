---
name: usage-window-hook
description: Install the prompt hook that tells the owner, once a window, when this PC's five-hour usage window is near its largest and when it resets. Use when the owner wants the usage window shown without checking by hand. It edits the repo's settings file.
---

# Usage window (hook)

Adds one UserPromptSubmit hook to a repo. It reads the transcripts of the last week on this PC and says nothing until
the current window passes 80% of the week's largest; then it gives one line, once per window.

## Steps

1. Run `usage-window-now` to see the figures the hook will use.
2. Ask the owner: "Add a prompt hook to `<repo>/.claude/settings.json` that shows the usage window near its
   largest? It is silent otherwise and adds no model tokens." Wait for a yes.
3. Install:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/budget/budget.window/install.py <repo>
   ```
4. Run the script's own self test:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/budget/budget.window/usage_window.py --selftest
   ```
5. Tell the owner the hook is silent until the window passes 80% of the week's largest.

## Report

```
HOOK:     UserPromptSubmit added to <repo>/.claude/settings.json
script:   <repo>/.claude/hooks/usage_window.py
selftest: ok | <fault>
```

## Rules

- Install only with the owner's yes. It edits settings.
- The hook reports only. It does not hold back a prompt.
