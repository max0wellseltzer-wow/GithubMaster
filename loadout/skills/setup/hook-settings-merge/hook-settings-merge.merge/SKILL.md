---
name: hook-settings-merge-merge
description: Adds hooks, deny and ask rules to shared settings, append only. Use after the plan got a yes, or on "add this hook to the repo" or "deny this command". Runs only after a yes.
---

# Settings merge (merge)

This version writes the change. It keeps a copy of the old file in a new folder and prints that path, so the
change can be undone by hand.

## Steps

1. Run the plan first and show the owner its lines (see hook-settings-merge-plan). If the plan is empty, stop.
2. Ask, in these words: "This adds the lines below to <repo>/.claude/settings.json. Nothing is removed.
   Yes or no?" Show the `+` lines. Wait for the answer.
3. Only after a yes, apply the same spec file:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/hook-settings-merge/merge_plan.py <repo> <spec.json> --apply
   ```
4. Read the last two lines. The second one gives the path of the old file.
5. Run the plan again. It must say nothing new. Report:
   ```
   MERGED into <repo>/.claude/settings.json
   + <each added line>
   old file: <path>
   check: nothing new on a second run
   ```

## Rules

- Never apply without a yes in this conversation, and never with a spec the owner has not seen.
- Append-only: this skill never removes a rule or a hook. To remove one, the owner edits the file by hand.
- A hook that already exists under the same script is replaced in place, not doubled. Say so if it appears.
- The plan can add lines the spec did not list: a PowerShell form of each `Bash(...)` deny or ask rule, and the env line `GHM_OWNER`. Show them with the `+` lines and say the merge tool adds them, so the owner is not asked to approve lines they cannot place.
- Refused keys (anything but hooks, deny, ask) mean the spec is wrong. Fix the spec and plan again.

## When

Add hook groups, deny rules and ask rules to a repo's shared Claude settings file, append-only, so nothing already there is removed and a second run adds nothing. Use after hook-settings-merge-plan has shown the change and the owner has said yes, or when someone says "add this hook to the repo" or "deny this command". Writes the settings file, so it runs only after a yes.
