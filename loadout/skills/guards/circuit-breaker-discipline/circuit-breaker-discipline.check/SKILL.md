---
name: circuit-breaker-discipline-check
description: Checks the breaker hook works and says to change something after two identical failures. Use when a command failed the same way twice, a session loops on one error, or to confirm the breaker is installed.
---

# Circuit breaker discipline (check)

A command that fails the same way over and over wastes turns: each retry adds its output to the context. The rule:
after two identical failures, change something before the next try. The breaker hook refuses a third identical
retry on its own, but only if it is installed. This check tests the hook and reminds the session of the rule.

## Steps

1. Run the breaker's own test, which needs no repo:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/breaker/breaker.trip/breaker_trip.py --selftest
   ```
   It must print `BREAKER TRIP OK`.
2. See whether the repo's settings wire the hook:
   ```bash
   grep -c "breaker_trip.py" <repo>/.claude/settings.json
   ```
   Zero means the breaker is not installed in this repo. Say so. Do not install it from here.
3. Apply the rule to the failing command in front of you. Name what changes before the next try: the input,
   the file, the path, the flag, or the environment. A retry with nothing changed is the thing the rule forbids.
4. Report in this shape:
   ```
   BREAKER: selftest <PASS | FAIL>, installed <yes | no>
   failing:  <command>, failed <n> times the same way: <error, first line>
   change:   <what changes before the next try>
   ```

## Rules

- A failure the breaker counts is one with the same error text, digits ignored. Say so if the errors differed.
- Installing the breaker changes the repo's settings. Use `circuit-breaker-discipline-install` and ask first.
- A breaker refusal is not a reason to skip the work. Change the approach and say what was changed.

## When

Check that the repo's breaker hook works, and remind the session to change something after two identical command failures instead of retrying. Use when a command has failed the same way twice, when a session loops on one error, or to confirm the failure breaker is installed. Runs the breaker's own selftest; installs nothing.
