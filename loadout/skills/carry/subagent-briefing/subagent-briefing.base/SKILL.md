---
name: subagent-briefing
description: "Shows what a subagent is told at its start: the workspace's session-start hooks, cut to a byte cap. Use before starting a subagent, or when it seems to lack the workspace rules. Reads only."
---

# Subagent briefing

A subagent starts with none of the session's rules or what already exists. The briefing runs the workspace's own
session-start hooks and hands their output over, cut to a cap: 4,000 bytes in all, 1,600 per hook. This prints the
briefing a subagent would get, so it can be checked before the subagent starts.

## Steps

1. Print the briefing for a subagent type (use the type you plan to start, for example `helper`). Use the copy installed in this repo, because it runs this repo's own session-start hooks:
   ```bash
   test -f .claude/hooks/subagent_start.py || echo "subagent_start is not installed here"
   echo '{"agent_type": "<subagent type>"}' | python -S -B .claude/hooks/subagent_start.py
   ```
   If it is not installed, say so and stop: the subagents kit's install puts it in place.
2. Read the JSON it prints. Its `additionalContext` is what the subagent is given. Measure it:
   ```bash
   echo '{"agent_type": "<subagent type>"}' | python -S -B .claude/hooks/subagent_start.py | wc -c
   ```
3. Check the briefing holds the rule the subagent must follow. If a rule is missing, the fault is in the session-start hook, not here.
4. Give the report in this shape:

```
SUBAGENT BRIEFING
type:    <subagent type>
bytes:   <count, and the cap 4000>
hooks:   <which hooks spoke, or none>
missing: <rule the subagent would not get, or none>
```

## Rules

- Read only. Starting the subagent is the session's call, not this skill's.
- An empty briefing means the workspace has no session-start hook. Say so; do not write one here.
- Do not paste the whole briefing into the subagent's prompt: it arrives on its own.

## When

Show what a subagent is told at its start - the workspace's own session-start hooks, cut to a byte cap, so the subagent inherits the house rules without them being written twice. Use before starting a subagent, or when a subagent seems to lack the workspace rules. Reads only.
