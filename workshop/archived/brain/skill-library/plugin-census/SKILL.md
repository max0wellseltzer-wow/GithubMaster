---
name: plugin-census
description: One table of every plugin, marketplace, plugin cache folder and MCP server on this PC with a verdict from the transcripts - USED (its tools or skills were called), LOADED (listed to sessions, never called), FAILING (MCP server that failed to connect, with count and error code), OFF (installed, disabled, not listed), ORPHAN (cache folder of an uninstalled plugin), STALE-VER (another cached version beside the installed one). Reads installed_plugins.json, known_marketplaces.json, enabledPlugins in every settings file, ~/.claude.json and .mcp.json servers, and deferred_tools_delta failedMcpServers. Use this whenever Max asks what plugins or MCP servers are installed, which ones are used, why an MCP server keeps timing out, before installing or uninstalling a plugin, after an uninstall (did it leave a cache folder), and when a session sees "MCP server ... failed to connect". Reads only; it changes no setting (Max's Never list: "Switch off MT5, MetaEditor or MCP features unless Max says so.").
---

# plugin-census

## The problem
2026-10-26/27 the ruflo MCP server timed out at every session start and nobody could say which plugins were in
use, which were only taking listing space, and what typesafe and science-superpowers left behind after their
uninstall.

## Procedure
1. `python -I census.py --days 14` (`--project-dir DIR` for another project, `--json` for machines). It streams
   every transcript in the window, so it takes about two minutes here; run it alone (one heavy job at a time).
2. Report FAILING, ORPHAN, STALE-VER and "settings say off but sessions still list its skills" lines to Max as
   observations, with the counts, and leave each plugin as it is until his words name it (consent-scope).
3. For a cleanup he approves, `claude plugin uninstall` the plugin; ORPHAN folders are plain folders (delete
   files one by one, then rmdir; tv-guard blocks rm -r).

## Proof
`--selftest` 7/7 PASS (USED from Skill calls, OFF, STALE-VER, ORPHAN, plugin MCP timeout -> FAILING, configured
idle server -> NEVER-USED, tool-name vs config-name match). Live 2026-10-27, 14 days: plugin:ruflo-core:ruflo
FAILING 19x CONNECT_TIMEOUT, 0 calls; 17 more FAILING connector servers not in any local config (e.g.
claude-for-financial-advisors:vanguard-advisor-tools 70x ENDPOINT_NOT_FOUND); ORPHAN caches for
science-superpowers 0.1.0 and typesafe 0.5.7; ruflo-console has 0.49.2 installed and 0.49.3 on disk; four ruflo
plugins say enabled=false yet their skills were listed in the window; claude-in-chrome USED 153 calls.

## Limits
Plugin calls are matched by name: Skill "plugin:skill" and mcp__<server>__ tools. A plugin used only through its
hooks or agents shows LOADED. "Listed" covers the whole window, so a plugin disabled yesterday can still show as
listed. Connector servers from the desktop or web app are not in local config files; they show "not in any
config read". Tokens are not priced here (cost-myth-test, hook-cost-ledger).
