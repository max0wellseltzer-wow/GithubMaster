---
name: tool-rent
kind: check
does: Price one tool at a time: its start tokens on every turn against what it saves or wins on real tasks.
in: last
out: rent.md
cost: 3
---
Base: `bare:slim:noagent` (the smallest start, 6.2k on 2026-12-17). For each tool T that slim denies (Workflow, Skill,
Agent, WebSearch, Monitor, ...) make an arm that is the base with T allowed again (edit the deny list in a copy of
{{GHM}}/workshop/research/2026-12-17_start-layers/hybrids.py as a new layer `+T`). start-price each arm: T's rent = its start tokens minus the base's.
Then run the arms on one exam (arm-tournament, 3 rounds). A tool earns its keep when its arm's total billed tokens
per solved task beat the base by more than rent x median turns, or it solves more. Write {dir}/rent.md: tool, rent
per turn, net per task, solved, verdict (keep / deny / only-for-<kind of task>).
