---
name: fresh-or-continue-hook
description: Installs a stop hook that says once when a fresh session with a handoff has become cheaper. Use when the owner wants that warning on long sessions. Edits the repo's settings file.
---

# Fresh or continue (hook)

Adds one Stop hook to the repo. After a turn, it works out the ski-rental verdict from the session's transcript and,
when a fresh start now pays, shows the owner one line. It never blocks and never sends tokens to the model.

## Steps

1. Run `fresh-or-continue-check` once on a long session, to see the numbers the hook will use.
2. Ask the owner: "Add a Stop hook to `<repo>/.claude/settings.json` that says once when a fresh start with a
   handoff pays? It adds no tokens to the model." Wait for a yes.
3. Install with the defaults (a 3000-token handoff, 15000 tokens to get going again):
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/budget/budget.fresh/install.py <repo>
   ```
   Change the two numbers with `--handoff` and `--reread` only if the owner asks.
4. Run the installer's own self test:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/budget/budget.fresh/install.py --selftest
   ```
5. Tell the owner what it shows, and that it is silent on short sessions.

## Report

```
HOOK:    Stop, added to <repo>/.claude/settings.json
numbers: handoff <n>, re-read <n>
selftest: ok | <fault>
```

## Rules

- Install only with the owner's yes. It edits settings.
- The hook says a fresh start pays; it never starts one. The owner decides.

## When

Install a stop hook that tells the owner, once, when a fresh session with a handoff has become cheaper than going on in the current one, instead of checking by hand. Use when the owner wants that warning on long sessions in a repo. It edits the repo's settings file.
