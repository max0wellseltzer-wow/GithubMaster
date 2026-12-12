"""census - every plugin, marketplace and MCP server on this PC, and whether sessions use it, never use it, or it fails.

Sources: plugins/installed_plugins.json, plugins/known_marketplaces.json, plugins/cache/*/*/ (what is on disk),
enabledPlugins in ~/.claude/settings*.json and <project>/.claude/settings*.json, MCP servers in ~/.claude.json
(top level and per project), <project>/.mcp.json and each installed plugin's .mcp.json. Use comes from transcripts:
mcp__<server>__* tool calls, Skill calls to "<plugin>:<skill>", skill_listing names "<plugin>:...", and
deferred_tools_delta failedMcpServers.

  USED        a session called its tools or skills in the window
  LOADED      listed to sessions but never called
  FAILING     an MCP server that failed to connect (count, last error code)
  OFF         installed but enabledPlugins says false and nothing of it was listed
  ORPHAN      a cache folder for a plugin that is no longer installed (disk clutter)
  STALE-VER   another cached version beside the installed one (older or newer)

    python census.py [--days 14] [--project-dir C:\\Autotrade] [--json]
    python census.py --selftest
Stdlib only. Reads only.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HOME = Path.home()
MCPTOOL = re.compile(r'"name":\s*"mcp__([A-Za-z0-9_.-]+?)__')
SKILLUSE = re.compile(r'"skill":\s*"([\w.-]+):([\w.-]+)"')


def load(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def config(home: Path, project_dirs: list) -> dict:
    claude = home / ".claude"
    inst = load(claude / "plugins" / "installed_plugins.json").get("plugins", {})
    enabled = {}
    for f in [claude / "settings.json", claude / "settings.local.json"] + \
             [Path(d) / ".claude" / n for d in project_dirs for n in ("settings.json", "settings.local.json")]:
        for k, v in (load(f).get("enabledPlugins") or {}).items():
            enabled.setdefault(k, []).append((str(f), v))
    mcp = {}
    cj = load(home / ".claude.json")
    for k in cj.get("mcpServers") or {}:
        mcp[k] = "~/.claude.json"
    for proj, v in (cj.get("projects") or {}).items():
        for k in (v or {}).get("mcpServers") or {}:
            mcp.setdefault(k, f"~/.claude.json project {proj}")
    for d in project_dirs:
        for k in load(Path(d) / ".mcp.json").get("mcpServers") or {}:
            mcp.setdefault(k, str(Path(d) / ".mcp.json"))
    for pid, meta in inst.items():
        m = load(Path((meta[0] if isinstance(meta, list) else meta).get("installPath", "")) / ".mcp.json")
        for k in m.get("mcpServers") or m:
            if isinstance(k, str) and k != "mcpServers":
                mcp.setdefault(f"plugin:{pid.split('@')[0]}:{k}", f"plugin {pid}")
    cache = {}
    for v in (claude / "plugins" / "cache").glob("*/*/*"):
        if v.is_dir():
            cache.setdefault(f"{v.parent.name}@{v.parent.parent.name}", []).append(v.name)
    return {"installed": {k: (v[0] if isinstance(v, list) else v) for k, v in inst.items()}, "enabled": enabled,
            "mcp": mcp, "cache": cache,
            "markets": list(load(claude / "plugins" / "known_marketplaces.json"))}


def usage(projects: Path, days: float) -> dict:
    cutoff = time.time() - days * 86400
    tools, skills, listed, failed, err = Counter(), Counter(), set(), Counter(), {}
    for f in projects.glob("*/*.jsonl"):
        if f.stat().st_mtime < cutoff:
            continue
        for line in f.open(encoding="utf-8", errors="replace"):
            if "mcp__" in line and '"tool_use"' in line:
                for m in MCPTOOL.finditer(line):
                    tools[m.group(1)] += 1
            if '"Skill"' in line and '"tool_use"' in line:
                for m in SKILLUSE.finditer(line):
                    skills[m.group(1)] += 1
            if '"skill_listing"' in line or "failedMcpServers" in line:
                try:
                    a = json.loads(line).get("attachment") or {}
                except ValueError:
                    continue
                if a.get("type") == "skill_listing":
                    listed |= set(re.findall(r"^- ([\w.-]+):", a.get("content") or "", re.M))
                for s in a.get("failedMcpServers") or []:
                    failed[s.get("name", "?")] += 1
                    err[s.get("name", "?")] = s.get("errorCode", "")
    return {"tools": tools, "skills": skills, "listed": listed, "failed": failed, "err": err}


def norm_server(s: str) -> str:
    """mcp__plugin_ruflo-core_ruflo__x and 'plugin:ruflo-core:ruflo' name the same server."""
    return re.sub(r"[^a-z0-9]", "", s.lower().removeprefix("mcp__").replace("plugin", ""))


def verdicts(cfg: dict, use: dict) -> list:
    rows = []
    for pid, meta in cfg["installed"].items():
        name = pid.split("@")[0]
        en = cfg["enabled"].get(pid, [])
        on = [v for _, v in en]
        calls = use["skills"].get(name, 0) + sum(n for t, n in use["tools"].items()
                                                  if norm_server(name) in norm_server(t))
        if calls:
            v = "USED"
        elif name in use["listed"]:
            v = "LOADED"
        elif on and not any(on):
            v = "OFF"
        else:
            v = "LOADED?"
        note = f"enabled={on or 'unset'}; calls={calls}"
        if on and not any(on) and name in use["listed"]:
            note += "; settings say off but sessions still list its skills"
        rows.append((v, "plugin", pid, note))
        older = [x for x in cfg["cache"].get(pid, []) if x != meta.get("version")]
        if older:
            rows.append(("STALE-VER", "cache", pid, f"installed {meta.get('version')}; other version(s) on disk: {', '.join(sorted(older))}"))
    for pid, vers in cfg["cache"].items():
        if pid not in cfg["installed"]:
            rows.append(("ORPHAN", "cache", pid, f"not installed; folders {', '.join(vers)}"))
    for srv, src in cfg["mcp"].items():
        fails = sum(n for k, n in use["failed"].items() if norm_server(k) == norm_server(srv))
        calls = sum(n for t, n in use["tools"].items() if norm_server(t) == norm_server(srv))
        v = "FAILING" if fails and not calls else "USED" if calls else "NEVER-USED"
        code = next((e for k, e in use["err"].items() if norm_server(k) == norm_server(srv)), "")
        rows.append((v, "mcp", srv, f"from {src}; calls={calls} failed={fails} {code}".rstrip()))
    for srv, n in use["failed"].items():
        if not any(norm_server(srv) == norm_server(s) for s in cfg["mcp"]):
            rows.append(("FAILING", "mcp", srv, f"failed={n} {use['err'].get(srv, '')} (not in any config read)"))
    for t, n in use["tools"].items():
        if not any(norm_server(t) == norm_server(s) or norm_server(s) in norm_server(t)
                   for s in list(cfg["mcp"]) + list(cfg["installed"])):
            rows.append(("USED", "mcp", t, f"calls={n} (built-in or connector)"))
    return sorted(rows, key=lambda r: ("FAILING", "ORPHAN", "STALE-VER", "OFF", "LOADED?", "LOADED", "NEVER-USED",
                                       "USED").index(r[0]))


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        home = Path(td)
        pl = home / ".claude" / "plugins"
        (pl / "cache" / "mk" / "alpha" / "1.0").mkdir(parents=True)
        (pl / "cache" / "mk" / "alpha" / "0.9").mkdir(parents=True)
        (pl / "cache" / "mk" / "gone" / "2.0").mkdir(parents=True)
        (pl / "cache" / "mk" / "beta" / "1.0").mkdir(parents=True)
        (pl / "cache" / "mk" / "alpha" / "1.0" / ".mcp.json").write_text('{"srv": {}}', encoding="utf-8")
        inst = {"plugins": {"alpha@mk": [{"version": "1.0", "installPath": str(pl / "cache/mk/alpha/1.0")}],
                            "beta@mk": [{"version": "1.0", "installPath": str(pl / "cache/mk/beta/1.0")}]}}
        (pl / "installed_plugins.json").write_text(json.dumps(inst), encoding="utf-8")
        (home / ".claude" / "settings.json").write_text('{"enabledPlugins": {"beta@mk": false}}', encoding="utf-8")
        (home / ".claude.json").write_text('{"mcpServers": {"quiet": {}}}', encoding="utf-8")
        pr = home / "projects" / "p"
        pr.mkdir(parents=True)
        lines = [{"message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "alpha:go"}}]}},
                 {"attachment": {"type": "deferred_tools_delta",
                                 "failedMcpServers": [{"name": "plugin:alpha:srv", "errorCode": "CONNECT_TIMEOUT"}]}},
                 {"attachment": {"type": "skill_listing", "content": "- alpha:go: x\n- plain: y\n"}}]
        (pr / "s.jsonl").write_text("\n".join(json.dumps(l, separators=(",", ":")) for l in lines), encoding="utf-8")
        rows = verdicts(config(home, []), usage(home / "projects", 30))
        got = {(r[1], r[2]): r[0] for r in rows}
        ok["plugin with skill calls -> USED"] = got.get(("plugin", "alpha@mk")) == "USED"
        ok["disabled, unlisted plugin -> OFF"] = got.get(("plugin", "beta@mk")) == "OFF"
        ok["older cached version -> STALE-VER"] = got.get(("cache", "alpha@mk")) == "STALE-VER"
        ok["uninstalled cache folder -> ORPHAN"] = got.get(("cache", "gone@mk")) == "ORPHAN"
        ok["plugin MCP that timed out -> FAILING"] = got.get(("mcp", "plugin:alpha:srv")) == "FAILING"
        ok["configured, never called MCP -> NEVER-USED"] = got.get(("mcp", "quiet")) == "NEVER-USED"
        ok["tool name and config name match"] = norm_server("mcp__plugin_ruflo-core_ruflo") == \
            norm_server("plugin:ruflo-core:ruflo")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    dirs = [opt("--project-dir", r"C:\Autotrade")]
    cfg = config(HOME, dirs)
    rows = verdicts(cfg, usage(HOME / ".claude" / "projects", float(opt("--days", 14))))
    if "--json" in argv:
        print(json.dumps([dict(zip(("verdict", "kind", "name", "note"), r)) for r in rows], indent=1))
        return 0
    print(f"marketplaces: {', '.join(cfg['markets']) or '(none)'}")
    for v, kind, name, note in rows:
        print(f"{v:<10} {kind:<6} {name:<40} {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
