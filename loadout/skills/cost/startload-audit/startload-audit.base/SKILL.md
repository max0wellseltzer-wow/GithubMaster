---
name: startload-audit
description: "Measures in tokens what a session carries before anyone types: skills, MCP, settings, hooks, tools. Use when sessions start expensive, before adding a hook or skill, or asked what the start costs. Spends tokens; asks first."
---

# Start load audit

Starts a headless session in the repo and measures every part of what it was given before the first word.
It starts real sessions, so it costs tokens; ask the owner first.

## Steps

1. Ask: "This starts a real headless session in `<repo>` and costs tokens. Go ahead?" Wait for a yes.
2. Run the audit on the repo:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --startload <repo>
   ```
   It writes one row per part to `workshop/bench/usage.d/`.
3. Read the part table, largest first. The parts are: skills, MCP servers, user settings, hooks, tools, and the
   per-machine sections.
4. For each large part, say what in it could go: a skill not used, a server not called, a hook whose output is
   long. Never remove anything in this skill; removing is a settings change for the owner.

## Report

```
START:   <total tokens> tokens before the first word (one start, about)
biggest: <part> <tokens>, <part> <tokens>, <part> <tokens>
cut:     <part>: <what could go, and who decides>
rows:    workshop/bench/usage.txt (<n> rows added)
```

## Rules

- Ask before the run. Do not run it again to get a better number without asking.
- Numbers are the audit's own counts. Say which part they came from.

## When

Measure what a session carries before anyone types, skills, MCP servers, user settings, hooks, tools and per-machine parts, each in tokens. Use when sessions start expensive, before adding a start hook or a skill, or when asked what the start costs. It starts real sessions and spends tokens, so it asks first.
