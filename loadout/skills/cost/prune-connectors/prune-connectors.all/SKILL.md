---
name: prune-connectors-all
description: Turns off all claude.ai connectors for one repo. Use when none are used there and the owner wants "no claude.ai connectors" or to stop connector tool lists loading. Edits the repo's settings.
---

# Prune connectors (all)

Sets `disableClaudeAiConnectors` to true in the repo's `.claude/settings.json`, so no connector fetched from the
owner's claude.ai account loads in that repo. Other repos are not changed. The owner decides.

## Steps

1. Check no claude.ai connector was called in the repo's recent transcripts. Each one's tools carry its
   server name:
   ```bash
   grep -oh 'mcp__[A-Za-z0-9_.-]*__' ~/.claude/projects/<folder>/*.jsonl | sort | uniq -c
   ```
   `<folder>` is the repo's path with every other character than a letter or digit turned into `-`.
   Ask the owner which of the names are claude.ai connectors.
2. If any claude.ai connector has calls, say which and stop unless the owner still wants it off.
3. Ask: "Set `disableClaudeAiConnectors` to true in `<repo>/.claude/settings.json`? No claude.ai connector loads
   in this repo afterwards." Wait for a yes.
4. Set it:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/tools/tools.connectors/install.py <repo> --all-claude-ai
   ```
5. Check the key is `true` in `<repo>/.claude/settings.json`.
6. Note the limit the tool's own docs give: this setting does not reach connectors that a cloud host hands a
   session itself. Say so to the owner.

## Report

```
SET:     disableClaudeAiConnectors = true in <repo>/.claude/settings.json
calls:   claude.ai connectors with calls in the window: <none | names>
not reached: connectors a cloud host hands the session itself (per the tool's docs)
next:    new sessions only
```

## Rules

- Never set it while a claude.ai connector has calls in the window, unless the owner says so after seeing them.
- This skill does not touch any other repo or the owner's account.

## When

Turn off every claude.ai connector for one repo, so none of the connectors fetched from the owner's account loads in that repo's sessions, when none of them is used there. Use when the owner wants no claude.ai connectors in a repo, or asks to stop connector tool lists loading. It edits the repo's settings file.
