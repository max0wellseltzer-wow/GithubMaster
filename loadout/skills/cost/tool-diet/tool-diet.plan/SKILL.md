---
name: tool-diet-plan
description: List the tools a repo's sessions are handed at start but never call, with the ones kept on purpose, and change nothing. Use when sessions start heavy, before cutting any tool, or when asked which tools are never used in this repo.
---

# Tool diet (plan)

Every tool a session is offered rides in every request. This lists the offered tools that the repo's recent
sessions never called. It writes nothing. To cut them, use `tool-diet-cut` after the owner says yes.

## Steps

1. Run the plan for the repo. It reads the transcripts only:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/tools/tools.unused/install.py <repo> --plan
   ```
2. Read the list: tools offered and never called, the ones kept by rule (planning, tasks, messages, files sent,
   and the basic shell and file tools), and the cut candidates.
3. Note the window: the tool reads the last sessions of the repo, not all of them.
4. Only if the owner asks for a real start, add `--start <model>`. That starts one real session and costs a small
   call. Ask first.
5. Report the candidates. Do not cut anything here.

## Report

```
OFFERED:  <n> tools, <n> never called in the window
KEPT:     <n> (by rule: <examples>)
CUT CANDIDATES: <n>: <names, or first ten and "and n more">
tokens:   not measured (plan only) | <n> with --start
```

## Rules

- The plan writes nothing. Say so in the report.
- A tool a session called once in the window is not a candidate.
