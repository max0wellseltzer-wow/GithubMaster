"""compareGHM - two workspaces side by side: every difference in what a Claude session is given and allowed there.

    python loadout/compareGHM.py <wsA> <wsB> [--all] [--json]     (ghm compare <wsA> <wsB>)
    python loadout/compareGHM.py --selftest

Why: the same request acts differently in two folders, and nobody can say why without opening a dozen files in each.
A session's behaviour is set by what it is handed before the first prompt, and all of that is files: the
instruction text Claude Code loads (CLAUDE.md, CLAUDE.local.md, .claude/CLAUDE.md), the hooks that run on its events
(settings.json, settings.local.json, switchboard slots that are on, startpack lines: hookkit.hooks_in_force), the
permission rules, the settings levers (model, outputStyle, ...), the skills, the agents, the MCP servers and the
GHM stack recorded in config/stack.txt. This reads each of those in both folders and prints only what differs.

Read-only: it runs no hook and writes nothing. A hook is named by its script (`rtk_guard.py`), so the same piece
installed from two clones at two paths is one hook, not two. Exit 0 when nothing differs, 1 when something does,
2 when a folder is missing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOWN = 8                                     # names listed per side and row before "+N more" (--all lists them all)
START_FILES = ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")
SCRIPT = re.compile(r"""[^\s"'=]+\.(?:py|sh|ps1|js|mjs|cjs|ts|rb|exe|cmd|bat)\b""")


def hooks(ws: Path) -> list[dict]:
    sys.path[:0] = [p for p in [str(HERE / "kits")] if p not in sys.path]
    import hookkit
    try:
        return [row for row in hookkit.hooks_in_force(ws) if not row["runner"]]
    except Exception:                         # a broken workspace is still compared on everything else
        return []


def hook_name(command: str) -> str:
    """The script a hook runs (its basename), else the command itself, short: a path is not an identity."""
    found = SCRIPT.findall(command.replace("\\", "/"))
    if found:
        return found[-1].rsplit("/", 1)[-1]
    text = " ".join(command.split())
    return text if len(text) <= 40 else text[:37] + "..."


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def read(ws: Path) -> dict:
    """What a session in <ws> is handed, as sets and numbers that compare."""
    settings = [_json(ws / ".claude" / n) for n in ("settings.json", "settings.local.json")]
    start = {name: len((ws / name).read_bytes()) for name in START_FILES if (ws / name).is_file()}
    rules = {f"{kind} {rule}" for s in settings for kind in ("allow", "ask", "deny")
             for rule in ((s.get("permissions") or {}).get(kind) or []) if isinstance(rule, str)}
    levers = {}
    for s in settings:                         # settings.local.json wins, as in Claude Code
        levers.update({k: json.dumps(v, sort_keys=True) for k, v in s.items()
                       if k not in ("hooks", "permissions", "$schema") and not isinstance(v, (dict, list))})
        levers.update({f"env.{k}": str(v) for k, v in (s.get("env") or {}).items()})
    stack = []
    try:
        stack = [line.strip() for line in (ws / "config" / "stack.txt").read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    except OSError:
        pass
    skills = {p.parent.name for p in (ws / ".claude" / "skills").glob("*/SKILL.md")}
    agents = {p.stem for p in (ws / ".claude" / "agents").glob("*.md")}
    mcp = set((_json(ws / ".mcp.json").get("mcpServers") or {}).keys())
    return {"start": start, "hooks": {f"{h['event']} {hook_name(h['command'])}" for h in hooks(ws)},
            "rules": rules, "levers": levers, "stack": stack, "skills": skills, "agents": agents, "mcp": mcp}


def diff(a: dict, b: dict) -> list[dict]:
    """One row per kind that differs: {kind, a, b, only_a, only_b, note}."""
    rows = []
    sa, sb = sum(a["start"].values()), sum(b["start"].values())
    if a["start"] != b["start"]:
        rows.append({"kind": "start text", "a": sa, "b": sb, "only_a": [], "only_b": [],
                     "note": f"bytes Claude Code loads before the first prompt (~{sa // 4} vs ~{sb // 4} tokens): "
                             + ", ".join(f"{n} {a['start'].get(n, '-')}/{b['start'].get(n, '-')}"
                                         for n in START_FILES if n in a["start"] or n in b["start"])})
    if a["stack"] != b["stack"]:
        rows.append({"kind": "stack", "a": len(a["stack"]), "b": len(b["stack"]),
                     "only_a": [x for x in a["stack"] if x not in b["stack"]],
                     "only_b": [x for x in b["stack"] if x not in a["stack"]], "note": "config/stack.txt lines"})
    for kind, key in (("hooks", "hooks"), ("permissions", "rules"), ("skills", "skills"), ("agents", "agents"),
                      ("mcp servers", "mcp")):
        if a[key] != b[key]:
            rows.append({"kind": kind, "a": len(a[key]), "b": len(b[key]),
                         "only_a": sorted(a[key] - b[key]), "only_b": sorted(b[key] - a[key]), "note": ""})
    levers = sorted(k for k in set(a["levers"]) | set(b["levers"]) if a["levers"].get(k) != b["levers"].get(k))
    if levers:
        rows.append({"kind": "settings", "a": len(a["levers"]), "b": len(b["levers"]),
                     "only_a": [f"{k}={a['levers'][k]}" for k in levers if k in a["levers"]],
                     "only_b": [f"{k}={b['levers'][k]}" for k in levers if k in b["levers"]], "note": ""})
    return rows


def render(wa: Path, wb: Path, rows: list[dict], everything: bool) -> str:
    out = [f"compare  A {wa.as_posix()}", f"         B {wb.as_posix()}"]
    for r in rows:
        out.append(f"  {r['kind']:<12} A {r['a']:>6,}   B {r['b']:>6,}" + (f"   {r['note']}" if r["note"] else ""))
        for side, names in (("A", r["only_a"]), ("B", r["only_b"])):
            keep = names if everything else names[:SHOWN]
            out += [f"      only {side}  {n}" for n in keep]
            if len(names) > len(keep):
                out.append(f"      only {side}  +{len(names) - len(keep)} more (--all)")
    out.append(f"DIFFERENT: {len(rows)} kinds differ" if rows else "SAME: a session is handed the same in both")
    return "\n".join(out)


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp, "a"), Path(tmp, "b")
        for ws in (a, b):
            (ws / ".claude").mkdir(parents=True)
        assert not diff(read(a), read(b)), "two empty folders differ"
        (a / "CLAUDE.md").write_text("x" * 400)
        (a / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "permissions": {"deny": ["Bash(rm -rf*)"]},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": f"python -B {a.as_posix()}/.claude/hooks/rtk_guard.py"}]}]}}))
        (b / ".claude" / "settings.json").write_text(json.dumps({
            "model": "sonnet", "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rtk_guard.py"'}]}]}}))
        (b / ".claude" / "skills" / "tdd").mkdir(parents=True)
        (b / ".claude" / "skills" / "tdd" / "SKILL.md").write_text("---\nname: tdd\n---\n")
        rows = {r["kind"]: r for r in diff(read(a), read(b))}
        assert "hooks" not in rows, f"one hook at two paths was counted twice: {rows.get('hooks')}"
        assert rows["start text"]["a"] == 400 and rows["start text"]["b"] == 0, rows["start text"]
        assert rows["permissions"]["only_a"] == ["deny Bash(rm -rf*)"], rows["permissions"]
        assert rows["skills"]["only_b"] == ["tdd"], rows["skills"]
        assert rows["settings"]["only_a"] == ['model="opus"'] and rows["settings"]["only_b"] == ['model="sonnet"']
        text = render(a, b, list(rows.values()), False)
        assert text.endswith("DIFFERENT: 4 kinds differ"), text
        assert hook_name('node "C:\\x\\y\\guard.mjs" --fast') == "guard.mjs"
        assert hook_name("echo hi") == "echo hi"
    print("compareGHM selftest OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ghm compare", description="two workspaces: what a session is handed in each")
    ap.add_argument("a", nargs="?")
    ap.add_argument("b", nargs="?")
    ap.add_argument("--all", action="store_true", help="list every name, not the first 8 per side")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    o = ap.parse_args(argv)
    if o.selftest:
        return selftest()
    if not (o.a and o.b):
        ap.print_usage()
        return 2
    wa, wb = Path(o.a).resolve(), Path(o.b).resolve()
    for ws in (wa, wb):
        if not ws.is_dir():
            print(f"REFUSED: {ws.as_posix()} is not a folder")
            return 2
    rows = diff(read(wa), read(wb))
    print(json.dumps({"a": wa.as_posix(), "b": wb.as_posix(), "differ": rows}) if o.json
          else render(wa, wb, rows, o.all))
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
