---
name: prune-connectors-named
description: Denies named MCP servers a repo never calls, so their tool lists stop riding in every request. Use when sessions start with unused server tools and the owner names which to drop. Edits the repo's settings file.
---

# Prune connectors (named)

Adds the named servers to `deniedMcpServers` in the repo's `.claude/settings.json`. A denied server is refused
wherever it is defined, including a claude.ai connector. The owner names the servers; this skill only checks them.

## Steps

1. List the servers the repo's transcripts called. Tool names carry the server name as `mcp__<server>__<tool>`:
   ```bash
   grep -oh 'mcp__[A-Za-z0-9_.-]*__' ~/.claude/projects/<folder>/*.jsonl | sort | uniq -c
   ```
   `<folder>` is the repo's path with every other character than a letter or digit turned into `-`.
   A server with no count was never called in those transcripts.
2. Show the owner the servers with no calls. Ask which to drop, and by the name Claude Code shows for it (for a
   claude.ai connector that is the name with its prefix, such as "claude.ai Slack"). Wait for a yes.
3. Add each named server:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/tools/tools.connectors/install.py <repo> --deny "<server name>"
   ```
   Repeat `--deny` with each name, or give several names in one call.
4. Check `deniedMcpServers` in `<repo>/.claude/settings.json` lists them.

## Report

```
DENIED:  <names> in <repo>/.claude/settings.json (deniedMcpServers)
calls:   <server>: <n> calls in the window, or none
next:    new sessions only
```

## Rules

- Deny only the names the owner gave. A server with calls in the window needs the owner's explicit yes.
- Undoing it is an edit to the same settings key: ask first.

## When

Deny named MCP servers that a repo's sessions never call, so their tool lists stop riding in every request. Use when a session starts with tools from a server nobody used in the repo, after the owner names the servers to drop. It edits the repo's settings file.
