---
name: novice-operator
description: Checks whether a step list can be followed literally by someone with no context, flagging steps with no command verb, vague verbs (handle, fix, check), unresolved references (it, the thing), missing paths or values and unstated success conditions. Use this whenever Max hands a runbook, handoff or checklist to another session or to his future self. Pairs with pov-core, literal-execution, handoff-pack and read-as-code.
---

# novice-operator

A **persona** lens: the steps are followed by a newcomer who does exactly what is written and knows nothing else. Per step it flags NO VERB, VAGUE VERB (handle, fix, check, ensure...), DANGLING REF (it, as usual), UNINTRODUCED "the X" (a definite thing no earlier step created or named), NO HANDLE (an action with no command, path, flag or value) and COMPOUND steps. At plan level it checks whether any step says how to know it worked.

## The tool (ships with this skill)

`novice_operator.py` - pure stdlib on pov-core, selftest 7/7. Reads a step list (`plan`; plain text is split into lines).

```
python novice_operator.py RUNBOOK.md
python novice_operator.py --selftest
```
Example: `step 2 'rebuild the cache': UNINTRODUCED 'the cache' - which one, where?; NO HANDLE (no command, path, flag or value)`

## Uses and limits

- Use it on handoff packs, RESTART notes, scheduled-task instructions and cloud-job briefs.
- Words inside backticks and paths are treated as commands, not prose, so `check.py` is not a vague verb.
- The verb list is English and tuned to this workspace. "The X" counts as introduced if any of its content words appeared earlier, so it misses a different thing with the same name.
- It cannot run the steps. literal-execution is the next level up.
