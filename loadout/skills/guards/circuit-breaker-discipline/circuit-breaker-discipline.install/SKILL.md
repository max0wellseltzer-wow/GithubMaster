---
name: circuit-breaker-discipline-install
description: Installs a hook refusing a command that failed the same way three times until a file is edited. Use when a session keeps retrying a failing command, or the owner asks for the failure breaker. Asks first.
---

# Circuit breaker discipline (install)

This adds the breaker: after three identical failures in a row, the next identical command is refused until a
file is edited or the command is sent again. It refuses by hook, so it works even when the session forgets the rule.

## Steps

1. Ask the owner first, in one line: "Install the failure breaker into <repo>? It adds hooks to
   .claude/settings.json and a file to .claude/hooks/." Wait for a yes. Ask too whether another count than 3 is wanted.
2. Install it. The default count is 3:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/breaker/breaker.trip/install.py <repo>
   ```
   Another count: add `--after N`. It is written into the repo's settings and a later install keeps it.
3. Check it: run `circuit-breaker-discipline-check` on the same repo. Its selftest must pass and the settings
   must show the hook.
4. Report in this shape:
   ```
   CIRCUIT BREAKER INSTALLED in <repo>: refuses after <N> identical failures
   hooks:  PreToolUse, PostToolUseFailure, PostToolUse (shell and edit tools)
   check:  selftest PASS, wired yes
   needs:  a Claude Code with the PostToolUseFailure event, else nothing is counted
   ```

## Rules

- Do not install without the owner's yes. Do not edit the settings by hand.
- The breaker needs the PostToolUseFailure event. Say so if the Claude Code version may not have it.

## When

Install the hook that refuses a shell command failing the same way three times running until a file is edited, so a session cannot loop on one error. Use when a session keeps retrying a failing command, or the owner asks for the failure breaker. Changes the repo's settings, so ask the owner first.
