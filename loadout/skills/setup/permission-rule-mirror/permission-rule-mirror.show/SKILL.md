---
name: permission-rule-mirror-show
description: Shows which forms of a permission rule exist and which are missing. Use when a rule fails on Windows or git -C, or asked 'does this rule cover PowerShell'. Reads only.
---

# Permission rule mirror (show)

Claude Code matches a rule against the command as it is typed. So a rule written for `Bash` alone can miss the
same command typed in PowerShell, or as `git -C <folder> push`. This check lists each form and where it is.

## Steps

1. Get the rule exactly as it is written in the settings, for example `Bash(git push --force*)`.
2. Run the check from anywhere, with the repo folder and the rule in quotes:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/permission-rule-mirror/rule_mirror.py <repo> "Bash(git push --force*)"
   ```
3. Read each line. `deny`, `ask` or `deny+ask` means the form is there. `MISSING` means it is not.
4. Report in this shape:
   ```
   RULE: <rule>
   <form>      <deny | ask | MISSING>
   ...
   <n> of <m> forms present; <k> missing
   next: nothing | permission-rule-mirror-add for the missing forms
   ```

## Rules

- Read only. Do not add a rule from this version.
- A rule that is not a Bash rule has one form. The check says so by listing a single line.
- A missing form is a gap, not an error in the file: say which command would slip through.

## When

Show which forms of one Bash permission rule a repo's Claude settings hold, for Bash, PowerShell and git -C, and which are missing. Use when a deny or ask rule seems not to work on Windows or with git -C, or when someone asks "is this rule in every form" or "does this rule cover PowerShell". Reads only and changes nothing; to add the missing forms, use permission-rule-mirror-add.
