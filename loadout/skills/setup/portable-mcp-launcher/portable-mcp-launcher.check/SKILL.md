---
name: portable-mcp-launcher-check
description: Checks .mcp.json starts the graph server on any PC, not a fixed path. Use when graph tools fail to load on another PC, cloud or Linux, or asked 'does the MCP config work on any machine'.
---

# Portable MCP launcher (check)

The `.mcp.json` file tells Claude Code how to start each MCP server. The graph server entry should run
`python -B .claude/hooks/graph_serve.py` by a path relative to the project. That works on any PC. An entry that
names `C:/Users/...` works on one PC only.

## Steps

1. Run the check on the repo folder:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/portable-mcp-launcher/mcp_launcher.py <repo>
   ```
2. Read the one line it prints:
   - `PORTABLE: ...`: the entry is right and its hook file is there.
   - `PORTABLE, BUT the hook file ... is missing`: the entry is fine, but the graph piece must be installed again.
   - `NOT PORTABLE: names <path>`: the entry holds a fixed path. Show the path.
   - `MISSING: no graphify entry`: the repo has no graph server entry.
3. Report in this shape:
   ```
   MCP graph entry: PORTABLE | NOT PORTABLE | MISSING
   names: <the fixed path, or nothing>
   hook file: present | missing
   next: nothing | portable-mcp-launcher-write | install the graph piece again
   ```

## Rules

- Read only. This version never edits `.mcp.json`.
- Other servers in `.mcp.json` are not checked. Say so if the owner asks about them.
- A "NOT PORTABLE" entry still works on the PC that wrote it. It only breaks elsewhere.

## When

Check whether a repo's .mcp.json starts the code graph server on any PC, or names a fixed path such as a drive letter or a home folder that works on one machine only. Use when the graph tools do not load on another PC, in a cloud session or on Linux, or when someone asks "does the MCP config work on any machine". Reads only and changes nothing; to fix the entry, use portable-mcp-launcher-write.
