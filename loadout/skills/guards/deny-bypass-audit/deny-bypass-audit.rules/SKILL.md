---
name: deny-bypass-audit-rules
description: Lists wrapper forms (rtk, env, bash -c, git -C, chains) that get past the repo's Bash deny rules. Use after adding a deny rule, asked 'can this be bypassed', or before trusting a guard. Runs nothing.
---

# Deny bypass audit (rules)

A permission rule is written for the plain command: `Bash(git reset --hard*)` does not see `rtk git reset --hard`
or `bash -c 'git reset --hard'`. This audit writes those wrapped forms as text and reports each one that no deny
rule covers. It runs no command. The probe text is never executed.

## Steps

1. Run it on the repo whose settings you test:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/deny-bypass-audit/bypass_probe.py <repo> --rules
   ```
   `<repo>` is the folder with `.claude/settings.json` (use `.` for the current folder).
2. Read the last two lines: the rule count and the gap count, then the gaps by wrapper.
3. For a gap that matters, name the wrapper and the rule it escapes.
4. Run the `deny-bypass-audit-hooks` version next: it shows which guard hooks stop each gap.
5. Report in this shape:
   ```
   DENY BYPASS AUDIT (rules): <rules> Bash deny rules, <probes> wrapped probes, <gaps> gaps
   by wrapper: <wrapper> <count>, ...
   escapes:    <rule> via <wrapper>, ...
   next:       deny-bypass-audit-hooks | add a rule | nothing to do
   ```

## Rules

- A gap is a question, not a proven hole. The permission system may match other forms. Say "not covered by a
  deny rule in text", not "bypassed".
- Only the repo's `.claude/settings.json` and `.claude/settings.local.json` are read. The user's own settings are
  not, so say so if the user's rules matter.
- The script exits 1 when gaps exist. That is the answer, not a failure.
- Adding a deny rule or editing settings changes the repo: propose the exact line, and ask the owner first.

## When

Check whether the repo's Bash deny rules can be got round by a wrapper such as rtk, env, bash -c, sh -c, git -C or a chained command. Use after adding a deny rule, when someone asks "can this be bypassed", or before trusting a guard. Reads the settings and runs nothing; it lists the wrapped forms no rule covers.
