---
name: deny-bypass-audit-hooks
description: Sends harmless wrapped forms of a denied command (rtk, env, bash -c, git -C) to the repo's Bash guards. Use when a guard may miss a wrapped command, after installing rtk, or to prove a guard works.
---

# Deny bypass audit (hooks)

A guard hook is a program that reads the command before it runs and answers refuse, ask or allow. This audit
gives each wrapped form of a denied command to each Bash hook of the repo as the hook's stdin event, and reads
the answer. The probe is text only. No command is run, and the hooks' own commands are not run either.

## Steps

1. Run it on the repo whose hooks you test:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/deny-bypass-audit/bypass_probe.py <repo> --hooks
   ```
2. Read the first line: how many python Bash hooks were asked. A hook that is not python (for example
   `rtk hook claude`) is not asked; say so in the report.
3. Read each `OPEN` line. It is a wrapped form that a deny rule covers in spirit and that no hook stops.
4. Check the guard works: `python3 -S -B {{GHM}}/loadout/skills/guards/deny-bypass-audit/bypass_probe.py --selftest`
   must print `selftest: PASS`.
5. Report in this shape:
   ```
   DENY BYPASS AUDIT (hooks): <hooks> hook(s) asked, <gaps> probes, <caught> caught, <open> open
   open:  <probe> (rule: <rule>), ...
   fix:   a guard that refuses the wrapper | a deny rule for it | accept the risk (owner's call)
   ```

## Rules

- Hooks are asked with a fake event only. Nothing typed here runs, and the answers are read, not acted on.
- A hook that refuses a probe does not prove the real command is refused: the probe is text, not a run.
- Adding a hook, a deny rule, or editing settings changes the repo. Propose it and ask the owner first.
- OPEN with no hook named is a finding for the owner. Do not hide it, and do not call it fixed until a rerun is clean.

## When

Send harmless probe commands that wrap a denied command (rtk, env, bash -c, git -C and more) to the repo's own Bash guard hooks, and report which ones refuse, ask or let each through. Use when a guard may miss a wrapped command, after installing rtk or herdr guards, or to prove a guard hook still works.
