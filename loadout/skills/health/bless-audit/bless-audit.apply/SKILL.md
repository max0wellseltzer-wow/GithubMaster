---
name: bless-audit-apply
description: Applies missing proven default settings to a repo, after a list and a yes, keeping a backup. Use when bless-audit-report shows MISSING and the owner wants them applied.
---

# Bless audit (apply)

This version applies the blessings that are missing and have an apply step. It changes the repo's shared settings:
an `ON` line adds a setting, a `KEPT-OFF` line removes one. Nothing is undone by the tool, so a copy is kept first.

## Steps

1. Run the report first (see bless-audit-report). List each missing blessing that the owner may want applied.
2. Ask, in these words: "Apply <n> missing blessings to <repo>? It adds or removes lines in its shared settings:
   <the list>. Yes or no?" Wait for the answer.
3. Only after a yes, keep a copy of the settings files in your scratch folder, so they can be put back by hand:
   ```bash
   cp <repo>/.claude/settings.json <repo>/.claude/settings.local.json <scratch folder>/
   ```
   Skip a file that is not there.
4. Apply:
   ```bash
   python -B {{GHM}}/loadout/blessGHM.py <repo> --apply
   ```
5. Run the report again. Report:
   ```
   APPLIED: <n> blessings
   still MISSING: <list, or none>
   copies kept at: <scratch folder>
   ```

## Rules

- Never apply without a yes in this conversation, and never a blessing the owner did not see.
- A `KEPT-OFF` blessing that the owner set on purpose is not reapplied: say so when the report shows it.
- Do not edit a settings file by hand in this step. The tool does it.

## When

Apply the missing proven defaults to a repo's settings, after showing the list and getting a yes, so the repo holds what the bench measured. Use when bless-audit-report shows MISSING blessings and the owner wants them applied. Changes the repo's shared settings, so it asks first and keeps a copy of the settings beforehand.
