"""doctor_cloud.py: which of a workspace's hooks, MCP servers and statusline go silent away from a local CLI, and
what carries each there instead.

    python -B doctor_cloud.py [<repo>]        one line per item; exit 0 (advisory: it finds, it never fails a run)
    python -B doctor_cloud.py --selftest

Three places a session runs, and what each loads from the workspace (the source of each column in brackets):
    local    the Claude Code CLI on a PC: settings hooks, statusLine, .mcp.json servers           [all]
    cloud    a claude.ai/code session (CLAUDE_CODE_REMOTE=true): settings hooks and .mcp.json servers run (doctorGHM
             --start reads the cloud receipt in every cloud session); no statusLine is drawn (a web page, no terminal)
    thread   a project thread, or a plugin-less cloud thread: no repo hooks, no repo MCP servers (deck/CLAUDE.md:
             "Project threads run no repo hooks", "Cloud sessions do not get Deck's hooks or MCP tools")
For each item silent somewhere, the carrier: a ghm-* plugin whose hooks.json runs the same script, a plugin mcp.json
naming the same server, or the workspace's CLAUDE.md naming the script (the session runs that step by hand); else
`none`. An installed copy cannot see the plugins: it says `not known here` and gives no count of carriers. The status
line's carrier, the ghm MCP server, counts only where .mcp.json names it. Reads only; writes nothing.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # hookkit: a neighbour once installed
import hookkit as kit  # noqa: E402

GHM = next((p.parent for p in Path(__file__).resolve().parents if p.name == "loadout"), None)
UNSEEN = "not known here"       # an installed copy sees no plugins, so it cannot say that nothing carries an item
SCRIPT = re.compile(r"([\w.-]+\.(?:py|sh|ps1|exe))")


def read(path: Path) -> dict:
    try:
        got = json.loads(path.read_text(encoding="utf-8-sig"))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def items(repo: Path) -> list[tuple[str, str]]:
    """(kind, name) of every hook script, MCP server and statusline the workspace sets. Where a switchboard runs the
    hooks, its slots are the hook scripts: settings.json names only the board."""
    out = []
    for row in kit.hooks_in_force(repo):       # switchboard slots and startpack lines too, not the line that runs them
        if not row["runner"]:
            found = SCRIPT.findall(row["command"])
            out.append(("hook", f"{row['event']}:{found[-1] if found else row['command'][:40]}"))
    for name in ("settings.json", "settings.local.json"):
        settings = read(repo / ".claude" / name)
        if isinstance(settings.get("statusLine"), dict):
            found = SCRIPT.findall(str(settings["statusLine"].get("command", "")))
            out.append(("statusline", found[-1] if found else "statusLine"))
    out += [("mcp", name) for name in (read(repo / ".mcp.json").get("mcpServers") or {})]
    return list(dict.fromkeys(out))


def carriers(plugins: Path | None) -> tuple[dict, dict]:
    """{script: plugin} from every plugin's hooks.json, {server: plugin} from every plugin's mcp.json."""
    scripts, servers = {}, {}
    for folder in sorted(plugins.iterdir()) if plugins and plugins.is_dir() else []:
        text = (folder / "hooks.json").read_text(encoding="utf-8") if (folder / "hooks.json").is_file() else ""
        for script in SCRIPT.findall(text):
            scripts.setdefault(script, folder.name)
        for server in read(folder / "mcp.json").get("mcpServers") or {}:
            servers.setdefault(server, folder.name)
    return scripts, servers


def rows(repo: Path, plugins: Path | None) -> list[str]:
    scripts, servers = carriers(plugins)
    guide = (repo / "CLAUDE.md").read_text(encoding="utf-8", errors="replace") if (repo / "CLAUDE.md").is_file() else ""
    out, listed = [], items(repo)
    for kind, name in listed:
        cloud = "no" if kind == "statusline" else "yes"
        script = name.split(":", 1)[-1]
        carrier = (f"plugin {scripts[script]}" if kind == "hook" and script in scripts else
                   f"plugin {servers[name]}" if kind == "mcp" and name in servers else
                   "CLAUDE.md step" if script and script in guide else
                   "ghm MCP ghm_status/ghm_usage" if kind == "statusline" and ("mcp", "ghm") in listed else
                   "none" if plugins else UNSEEN)
        out.append(f"{kind:10} {name:40} local yes  cloud {cloud:3}  thread no   carried by: {carrier}")
    return out


def main(argv: list) -> int:
    repo = Path(argv[0] if argv else ".").resolve()
    found = rows(repo, GHM / "loadout" / "plugins" if GHM else None)
    where = "cloud" if os.environ.get("CLAUDE_CODE_REMOTE") == "true" else "local"
    print("\n".join(found) if found else "no hook, MCP server or statusline set here")
    bare = sum(line.endswith("carried by: none") for line in found)
    carried = (f"{len(found) - bare} carried in a thread, {bare} silent there" if GHM else
               f"{sum('  cloud no' in line for line in found)} not run in a cloud session; what carries them is known only to GithubMaster's own copy")
    print(f"CLOUD PARITY: {len(found)} items, {carried} (this session: {where})")
    return 0


def selftest() -> int:
    import shutil
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "deck"                       # the hooks behind a switchboard: its slots are the hook scripts
        (deck / ".claude").mkdir(parents=True)
        (deck / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/switchboard.py" run Stop'}]}]}}), encoding="utf-8")
        (deck / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"event": "Stop", "matcher": "", "mode": mode, "command": f'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"'}
            for name, mode in (("slotted", "on"), ("silenced", "off"))]}), encoding="utf-8")
        listed = [name for kind, name in items(deck) if kind == "hook"]
        bad += [f"a switchboard's slots are not listed as its hook scripts: {listed}"] * (
            not any("slotted.py" in name for name in listed) or any("silenced.py" in name or "switchboard.py" in name for name in listed))
        repo, plugins = Path(tmp) / "ws", Path(tmp) / "plugins"
        (repo / ".claude").mkdir(parents=True)
        (plugins / "ghm-x").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text(json.dumps({
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/carried.py"'},
                {"type": "command", "command": "python -B .claude/hooks/bare.py"}]}],
                "Stop": [{"hooks": [{"type": "command", "command": "python -B .claude/hooks/told.py"}]}]},
            "statusLine": {"type": "command", "command": "python -S -B .claude/hooks/glance.py"}}), encoding="utf-8")
        (repo / ".mcp.json").write_text('{"mcpServers": {"ghm": {}, "lone": {}}}', encoding="utf-8")
        (repo / "CLAUDE.md").write_text("At stop run told.py by hand.\n", encoding="utf-8")
        (plugins / "ghm-x" / "hooks.json").write_text('{"hooks": {"x": "${CLAUDE_PLUGIN_ROOT}/a/carried.py"}}',
                                                       encoding="utf-8")
        (plugins / "ghm-x" / "mcp.json").write_text('{"mcpServers": {"ghm": {}}}', encoding="utf-8")
        got = "\n".join(rows(repo, plugins))
        want = {"PreToolUse:carried.py": "plugin ghm-x", "PreToolUse:bare.py": "none", "Stop:told.py": "CLAUDE.md step",
                "glance.py": "ghm MCP", f"{'mcp':10} ghm ": "plugin ghm-x", "lone": "none"}
        for name, carrier in want.items():
            line = next((ln for ln in got.splitlines() if name in ln), "")
            bad += [f"{name!r}: wanted carrier {carrier!r}, got {line!r}"] * (carrier not in line)
        bad += ["statusline said to draw in cloud"] * ("cloud no" not in next(
            (ln for ln in got.splitlines() if ln.startswith("statusline")), ""))
        (repo / ".mcp.json").write_text('{"mcpServers": {"lone": {}}}', encoding="utf-8")
        line = next(ln for ln in rows(repo, plugins) if ln.startswith("statusline"))
        bad += [f"a ghm MCP server that is not there carries the status line: {line}"] * ("carried by: none" not in line)
        shutil.copytree(HERE, repo / ".claude" / "hooks")               # as installed: beside hookkit.py, no GithubMaster around it
        shutil.copy(kit.__file__, repo / ".claude" / "hooks")
        told = subprocess.run([sys.executable, "-B", str(repo / ".claude/hooks/doctor_cloud.py"), str(repo)], capture_output=True, text=True).stdout
        bad += [f"the installed copy gives a count of carriers it cannot see: {told[-200:]}"] * (
            "silent there" in told or "PreToolUse:bare.py" not in told or "5 items" not in told)
        bad += ["the installed copy says none where it cannot look"] * ("carried by: none" in told)
        bad += ["an empty workspace listed items"] * bool(rows(Path(tmp) / "none", plugins))
    for item in bad:
        print("  " + item)
    print("doctor_cloud FAILED" if bad else "doctor_cloud OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
