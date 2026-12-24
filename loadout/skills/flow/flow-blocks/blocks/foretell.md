---
name: foretell
kind: think
does: Say for each file how likely the next commits are to change it.
in: PAST.md
out: FORECAST.json
skill: bet-first
gate: works prophecy seal
cost: 2
---
Give this step to a helper started clean (the Agent tool, or a new session): it gets the lines below and nothing you know.

> Read {dir}/PAST.md and nothing else: not the repo, not git, not `sealed`. It lists files and the commits up to a moment. For each file give the
> chance, 0 to 1, that at least one of the next {span} commits changes it. Think about where the work was heading, not only how often each
> file changed: what was just begun, what was just finished, what a fix today breaks tomorrow. Write {dir}/FORECAST.json: {"<file>": 0.4} for every file.
