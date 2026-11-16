"""Add to a repo's shared files without removing anything, so pieces stack in any order.

Every guard and kit writes the files other pieces also write through these four functions.
Each only appends what is missing, so a second install adds nothing and no piece can drop
another's entries.

    merge(repo, hooks, deny)       .claude/settings.json: hook groups and deny rules
    allow_new(repo, patterns)      config/allowed-new.txt: where a kit's files may go, which
                                   every layout guard reads, so a kit's files are never strays
    ignore(repo, lines)            .gitignore
    mcp_server(repo, name, spec)   .mcp.json: one server, others kept
    plugins(repo, switches)        .claude/settings.json: enabledPlugins, a switch already set is kept

    python settings_merge.py --selftest
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCHEMA = "https://json.schemastore.org/claude-code-settings.json"


def merge(repo: Path, hooks: dict | None = None, deny: list | None = None) -> dict:
    """Append each hook group and deny rule that is not already present. Returns the new settings."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    if deny:
        have = settings.setdefault("permissions", {}).setdefault("deny", [])
        have.extend(rule for rule in deny if rule not in have)
    for event, groups in (hooks or {}).items():
        have = settings.setdefault("hooks", {}).setdefault(event, [])
        have.extend(group for group in groups if group not in have)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return settings


def append_lines(path: Path, lines: list, header: str = "") -> list:
    """Append each line not already in the file. Returns the lines added."""
    have = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    missing = [line for line in lines if line not in have]
    if missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        block = ([header] if header and header not in have else []) + missing
        lead = "\n" if have and have[-1] else ""
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(lead + "\n".join(block) + "\n")
    return missing


def allow_new(repo: Path, patterns: list, by: str = "") -> list:
    return append_lines(Path(repo) / "config" / "allowed-new.txt", patterns, "# added by " + by if by else "")


def ignore(repo: Path, lines: list, by: str = "") -> list:
    return append_lines(Path(repo) / ".gitignore", lines, "# added by " + by if by else "")


def mcp_server(repo: Path, name: str, spec: dict) -> None:
    target = Path(repo) / ".mcp.json"
    config = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    config.setdefault("mcpServers", {})[name] = spec
    target.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def plugins(repo: Path, switches: dict) -> dict:
    """Set enabledPlugins entries the repo's settings do not have yet. One already there is kept."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("enabledPlugins", {})
    for name, on in switches.items():
        have.setdefault(name, on)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return have


def selftest() -> int:
    import tempfile

    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        plugins(repo, {"a@m": False, "b@m": False})
        merge(repo, deny=["Read(.env)"])
        if plugins(repo, {"a@m": True, "c@m": False}) != {"a@m": False, "b@m": False, "c@m": False}:
            problems.append("plugins changed a switch already set, or dropped one")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "env": {"X": "1"}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "a"}]}]}}), encoding="utf-8")
        b = {"hooks": [{"type": "command", "command": "b"}]}
        merge(repo, {"Stop": [b], "SessionStart": [b]}, ["Read(.env)", "Bash(rm -rf*)"])
        out = merge(repo, {"Stop": [b]}, ["Bash(rm -rf*)"])
        if out.get("model") != "opus" or out.get("env") != {"X": "1"}:
            problems.append("a key it was not given changed")
        if out["permissions"]["allow"] != ["Bash(ls)"]:
            problems.append("permissions.allow changed")
        if out["permissions"]["deny"] != ["Read(.env)", "Bash(rm -rf*)"]:
            problems.append("deny is not the union in order: " + str(out["permissions"]["deny"]))
        if [g["hooks"][0]["command"] for g in out["hooks"]["Stop"]] != ["a", "b"]:
            problems.append("an existing Stop hook was dropped, or a group was added twice")
        if out["hooks"]["SessionStart"] != [b]:
            problems.append("a new event was not added")
        (repo / ".gitignore").write_text("x/\n", encoding="utf-8")
        ignore(repo, ["y/", "x/"], "kit")
        ignore(repo, ["y/"], "kit")
        if (repo / ".gitignore").read_text(encoding="utf-8").splitlines() != ["x/", "", "# added by kit", "y/"]:
            problems.append("ignore did not append once: " + repr((repo / ".gitignore").read_text()))
        allow_new(repo, [".obsidian/*"])
        allow_new(repo, [".obsidian/*"])
        if (repo / "config/allowed-new.txt").read_text(encoding="utf-8") != ".obsidian/*\n":
            problems.append("allow_new did not add exactly once")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "o"}}}), encoding="utf-8")
        mcp_server(repo, "graphify", {"command": "g"})
        servers = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
        if set(servers) != {"other", "graphify"}:
            problems.append("mcp_server dropped another server")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SETTINGS MERGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
