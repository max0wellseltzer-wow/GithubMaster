---
name: portable-mcp-launcher-write
description: Rewrites the graph server entry in .mcp.json to the portable form. Use after portable-mcp-launcher-check says NOT PORTABLE, or on 'make the MCP config work on every machine'. Asks first.
---

# Portable MCP launcher (write)

This version rewrites one entry: the graph server, named `graphify` in `.mcp.json`. Other servers stay. The old
entry is printed, so it can be put back by hand.

## Steps

1. Check first, read only:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/portable-mcp-launcher/mcp_launcher.py <repo>
   ```
2. If the line says `PORTABLE` or `MISSING`, stop. A missing entry is the graph piece's job to add, not this one.
3. If it says `NOT PORTABLE`, ask, in these words: "The graph entry in <repo>/.mcp.json names <path>, which
   works on this PC only. Replace it with the portable entry? The other servers stay. Yes or no?"
   Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/portable-mcp-launcher/mcp_launcher.py <repo> --write
   ```
5. Read the output. It prints the old entry. If it says `REFUSED`, the hook file is missing: stop and say
   the graph piece must be installed first. Do not copy the file by hand.
6. Run the check again and report:
   ```
   WRITE: done | refused | nothing to do
   old entry: <the printed old entry>
   check now: PORTABLE | <the line>
   ```

## Rules

- Never write without a yes in this conversation.
- Only the graph entry changes. Do not touch other servers.
- The old entry is printed on purpose: keep it in the reply so the owner can restore it.

## When

Rewrite the graph server entry in a repo's .mcp.json to the portable form that starts on any PC, leaving the other servers as they are. Use after portable-mcp-launcher-check reports NOT PORTABLE, or when someone says "make the MCP config work on every machine". Writes the config file, so it asks first and runs only after a yes.
