---
name: upkeep-runbook-before
description: "Runs the pre-change checks: doctor, checkup and every selftest. Use before editing GithubMaster or a workspace, before a release, or asked 'what do I run before I change this'. Reads only."
---

# Upkeep runbook (before a change)

GithubMaster's upkeep vault lists the commands to run, so nobody has to be told them twice. This version runs the
"before a change" part, in order, and records what was already wrong before the change starts.

## Steps

1. Read the page, so the owner sees its source:
   ```bash
   cat {{GHM}}/workshop/vaults/upkeep/VAULT.md
   ```
   Use the section "Before a change".
2. Run the three checks in order. All are read only:
   ```bash
   python -B {{GHM}}/loadout/doctorGHM.py <workspace repo>
   python -B {{GHM}}/workshop/bench/checkupGHM.py
   python -B {{GHM}}/workshop/bench/benchGHM.py --selftests
   ```
   Skip the first one when the change is only to GithubMaster itself, and say so.
3. To find where a thing is before opening files, use the card index named in the page:
   ```bash
   python {{GHM}}/loadout/kits/find/fractal/fractal.base/fractal.py find "<words>"
   ```
4. Report in this shape:
   ```
   BEFORE CHANGE:
   doctor:    OK | <n> faults
   checkup:   OK | <n> faults
   selftests: OK | <n> failing
   already wrong (fix or accept before you start): <list, or none>
   ```

## Rules

- Read only. Nothing here changes a file.
- Record the faults before the change. A fault found after a change may have been there already.
- Never skip a step silently. If one cannot run, say which and why.

## When

Run the checks to do before a change to GithubMaster or to a workspace, in the order the upkeep vault gives - the doctor, GithubMaster's checkup and every piece's selftest. Use before editing GithubMaster, before a release, or when someone asks "what do I run before I change this". Reads only; the after-change steps are upkeep-runbook-after.
