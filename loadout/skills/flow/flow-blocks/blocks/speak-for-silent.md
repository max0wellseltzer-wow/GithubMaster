---
name: speak-for-silent
kind: think
does: For each guard that refused nothing, bring the act it exists for, or propose its retirement.
in: TRIAL.json
out: EXHIBITS.json, VERDICTS.md
skill: lessons-sweep, hook-preflight
gate: works rule_trial verdict
cost: 3
---
The trial said: {last}. All of it: {dir}/TRIAL.json.

For each guard the trial calls SILENT, open its script and find what it is for (BROKEN and REWROTE ones need no row: say in your note what is broken). Write {dir}/EXHIBITS.json:
{"guard": "<name>", "event": {"tool_name": "Bash", "tool_input": {"command": "..."}}}, an act it should refuse ({top} is the clone's path), or
{"guard": "<name>", "retire": "<why nobody would miss it>"}. A guard that speaks only in some state (a run is going, a file is there) gets that state too: "files": {"<path in the clone>": "<text>"}. A witness that is hard to find is a finding too: say so.
Nothing is switched off here: retiring is the owner's call. `lessons-sweep` shows which mistakes keep coming back.
