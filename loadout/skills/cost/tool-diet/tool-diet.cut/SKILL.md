---
name: tool-diet-cut
description: Deny the tools a repo's sessions are handed and never call, by bare-name rules in its settings, so they stop riding in every request. Use only after tool-diet-plan has shown the list and the owner has said yes. It edits the repo's settings file.
---

# Tool diet (cut)

Writes a bare-name deny rule into the repo's `.claude/settings.json` for each cut candidate. A denied tool is
removed from every request, and its definition with it. The owner decides; this skill does not decide.

## Steps

1. Run `tool-diet-plan` and show the owner the cut candidates in full.
2. Ask: "Add deny rules for these N tools to `<repo>/.claude/settings.json`? They are never called here, and
   planning, task, message and file tools are kept." Wait for a yes. A partial yes means only those names.
3. Cut:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/tools/tools.unused/install.py <repo>
   ```
   The tool refuses, and writes nothing, if the settings file's `permissions` is not an object.
4. Check the rules are in the file: look for the names under `permissions` and `deny` in
   `<repo>/.claude/settings.json`.
5. Tell the owner: the change applies to new sessions. The names can be restored by removing them from the
   deny list, which is an edit the owner asks for.

## Report

```
CUT:     <n> tools denied in <repo>/.claude/settings.json
names:   <names>
kept:    <n> by rule, and any the owner kept
next:    new sessions only; check the start with startload-audit if the owner asks
```

## Rules

- Cut only with the owner's yes, and only the names they accepted.
- Never cut a tool that a session in the window called, or a tool for planning, tasks or messages.
