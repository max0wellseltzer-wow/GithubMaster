---
name: permission-rule-mirror-add
description: Adds a Bash permission rule in every form (Bash, PowerShell, git -C), append only. Use when a rule must cover all shells or git -C, or on 'deny this in every shell'. Asks first.
---

# Permission rule mirror (add)

This version writes the rule. It appends each missing form to the chosen list of the repo's shared settings,
and never removes one. A repo's settings file is `.claude/settings.json`.

## Steps

1. Show the rule and its gaps first, read only:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/permission-rule-mirror/rule_mirror.py <repo> "<rule>"
   ```
2. Ask, in these words: "Add `<rule>` to the <deny | ask> list of <repo>/.claude/settings.json, in all four
   forms? It only adds lines. Yes or no?" Wait for the answer.
3. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/permission-rule-mirror/rule_mirror.py <repo> "<rule>" --add deny
   ```
   Use `--add ask` for the ask list.
4. Read the output. The last line must say every form is present. Report:
   ```
   ADDED: <rule> to <deny | ask>
   forms: <n> of <n> present
   note: the owner's name may also have been set in the file's env (merge does that when it is unset)
   ```

## Rules

- Never add a rule without a yes in this conversation.
- Append only. To remove a rule, the owner edits the file by hand.
- Use the same rule text as the owner wrote. Do not widen it (for example, do not change `git push --force*` to `git push*`) without asking.

## When

Add one Bash permission rule to a repo's deny or ask list in every form (Bash, PowerShell, git -C), append only, so the rule holds on Windows and with git -C too. Use when a deny or ask rule must cover a command in all shells, or when someone says "deny this in every shell". Writes the settings file, so it asks first and runs only after a yes.
