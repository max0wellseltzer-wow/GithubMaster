---
name: agent-tool-grant-minimal
description: Finds the smallest tool list an agent needs by trial removal. Use this whenever an agent has more tools than its job seems to need.
---

# agent-tool-grant-minimal

1. Read the agent file and its tool list.
2. Run its standard task with one tool removed in a temp copy of the agent file.
3. Record whether the task result stayed the same.
4. Report the minimal list, and note that tools were tried only one at a time.

Parents: restriction-matrix (rank by work needed) x apoptosis (remove only after repeated failure) x LOADOUT

Status: Method only: not yet tested on this project.
