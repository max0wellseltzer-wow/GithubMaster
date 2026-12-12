---
name: agent-pair-disagreement
description: Runs two agents on one job and studies what they disagree on rather than what they agree on. Use this whenever two reviewers give different answers.
---

# agent-pair-disagreement

1. Run agents from .claude/agents on the same input and keep both reports.
2. Split each into claims and match them.
3. List claims in only one report and claims that conflict.
4. Check the conflicts with the cheapest decider and report who was wrong.

Parents: dark-matter (study the residual) x rack-focus (what stays when focus shifts) x STEERING

Status: Method only: not yet tested on this project.
