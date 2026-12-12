---
name: agent-bypass-list
description: Lists the ways an agent could satisfy its prompt's words while defeating its purpose. Use this whenever an agent prompt gives limits that a worker might read narrowly.
---

# agent-bypass-list

1. Read the agent file in .claude/agents and extract each limit.
2. For each limit, write the narrowest reading that technically complies.
3. Mark which readings the prompt closes and which stay open.
4. Return open ones as suggested edits for Max; do not edit.

Parents: wardsmith (how a guard is bypassed) x guard-respect (allowed equivalents) x REFEREE

Status: Method only: not yet tested on this project.
