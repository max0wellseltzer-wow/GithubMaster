---
name: hook-settings-merge-plan
description: Previews what would be added to shared settings, writing nothing. Use before adding a hook or permission rule, or asked 'what would this change add' or 'is this rule already there'.
---

# Settings merge (plan)

The settings file of a repo is `.claude/settings.json`. A merge only appends: it adds each hook group, deny
rule and ask rule that is not there yet, and removes nothing. This plan shows the exact change first.

## Steps

1. Write the change as a small JSON file, outside the repo (for example in your scratch folder). Only the
   keys you need:
   ```json
   {
     "deny": ["Bash(git push --force*)"],
     "ask": [],
     "hooks": {
       "SessionStart": [{"matcher": "", "hooks": [{"type": "command", "command": "python -B .claude/hooks/<hook>.py"}]}]
     }
   }
   ```
2. Run the plan on the repo:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/hook-settings-merge/merge_plan.py <repo> <spec.json>
   ```
3. Read the lines it prints. Each `+` line is one thing that would be added. Each `hooks` line says how many
   groups the event has now and after.
4. Report in this shape:
   ```
   PLAN for <repo>/.claude/settings.json
   + deny: <rule>
   + ask: <rule>
   + hooks <event>: <n> -> <m> groups
   next: ask the owner, then run hook-settings-merge-merge
   ```
   If the plan prints nothing new, say so: every entry is already there.

## Rules

- This version writes nothing to the repo. It is safe to run at any time.
- A `Bash(...)` rule is written for both shells and for `git -C <folder>` as well: say so when a rule is added.
- The merge also sets the owner's name in the file's `env` when it is not set. The plan shows that line.
- Never add a hook or rule without the owner's yes. The next step is hook-settings-merge-merge, after that yes.

## When

Show what would be added to a repo's shared Claude settings file (hooks, deny rules, ask rules) before anything is written. Use before adding a hook or a permission rule to a repo, or when someone asks "what would this change add" or "is this rule already there". Writes nothing to the repo; the merge runs on a copy.
