"""Add to a repo's shared files without removing anything, so pieces stack in any order.

Every guard and kit writes the files other pieces also write through these four functions.
Each only appends what is missing, so a second install adds nothing and no piece can drop
another's entries.

    merge(repo, hooks, deny, ask)  .claude/settings.json: hook groups, deny and ask rules. A `Bash(...)` rule is
                                   written for PowerShell and for `git -C <folder>` too. A group that runs the
                                   same script with other python flags is replaced where it stands, so
                                   a newer installer run on an old workspace updates the hook and never
                                   doubles it. That re-run is the whole migrate step.
    check(repo, commands)          config/checks.txt: commands that must pass before a session ends
                                   (checks/gate/gate.base runs them). The list is protected here: only
                                   an installer adds a line, and no session edits or removes one.
    unhook(repo, needle)           .claude/settings.json: a piece removes its own retired hook
    piece(path)                    another piece's install.py, imported by path
    allow_new(repo, patterns)      config/allowed-new.txt: where a kit's files may go, which
                                   every layout guard reads, so a kit's files are never strays
    ignore(repo, lines)            .gitignore
    mcp_server(repo, name, spec)   .mcp.json: one server, others kept
    plugins(repo, switches)        .claude/settings.json: enabledPlugins, a switch already set is kept

    python settings_merge.py --selftest
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SCHEMA = "https://json.schemastore.org/claude-code-settings.json"
CHECKS = "config/checks.txt"
PROTECTED = "config/do-not-edit.txt"
PYTHON_FLAGS = re.compile(r"^python(\s+-[A-Za-z]+)*\s+")


def script(group: dict) -> tuple:
    """What a hook group runs, without python's own flags: `python -B x.py --stop` and
    `python -S -B x.py --stop` are the same hook."""
    return (group.get("matcher"),
            tuple(PYTHON_FLAGS.sub("python ", hook.get("command", "")) for hook in group.get("hooks", [])))


def forms(rules: list) -> list:
    """Claude Code matches a rule against the command as typed. So each `Bash(...)` rule is written for both
    shells, and each git rule also as `git -C <folder> ...`. Any other rule is returned as it is."""
    out = []
    for rule in rules:
        typed = rule[5:-1] if rule.startswith("Bash(") else ""
        spelled = [typed] + ([typed.replace("git ", "git -C * ", 1)] if typed.startswith("git ") else [])
        out += [f"{shell}({form})" for form in spelled for shell in ("Bash", "PowerShell")] if typed else [rule]
    return out


def merge(repo: Path, hooks: dict | None = None, deny: list | None = None, ask: list | None = None) -> dict:
    """Append each hook group, deny rule and ask rule that is not already present, a shell rule in every
    form (forms). Returns the new settings."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    for kind, rules in (("deny", deny), ("ask", ask)):
        if rules:
            have = settings.setdefault("permissions", {}).setdefault(kind, [])
            have.extend(rule for rule in forms(rules) if rule not in have)
    for event, groups in (hooks or {}).items():
        have = settings.setdefault("hooks", {}).setdefault(event, [])
        for group in groups:
            same = [i for i, old in enumerate(have) if script(old) == script(group)]
            if same:
                have[same[0]] = group
            else:
                have.append(group)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return settings


def piece(path: Path):
    """Import another piece's file by its path, so one installer can call another's install()."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(re.sub(r"\W", "_", path.parent.name + "_" + path.stem), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def unhook(repo: Path, needle: str) -> int:
    """Remove every hook group whose command mentions `needle`. For a piece retiring its OWN old hook
    when it is run on an older workspace; never for another piece's. Returns how many were removed."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    removed = 0
    for event, groups in list(settings.get("hooks", {}).items()):
        kept = [group for group in groups if not any(needle in hook.get("command", "") for hook in group.get("hooks", []))]
        removed += len(groups) - len(kept)
        if kept:
            settings["hooks"][event] = kept
        else:
            del settings["hooks"][event]
    if removed:
        target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return removed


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


def check(repo: Path, commands: list, by: str = "") -> list:
    """Add commands to the check list, creating and protecting it. Returns the commands added."""
    repo = Path(repo)
    append_lines(repo / CHECKS, ["# One command per line, run from the repo root. Each must exit 0 before a session ends.",
                                 "# Only an installer adds a line. Sessions cannot edit this file."])
    append_lines(repo / PROTECTED, [CHECKS])
    merge(repo, deny=[f"Edit({CHECKS})", f"Write({CHECKS})"])
    return append_lines(repo / CHECKS, commands, "# added by " + by if by else "")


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
        merge(repo, ask=["Bash(git commit*)"])
        out = merge(repo, {"Stop": [b]}, ["Bash(rm -rf*)"], ["Bash(git commit*)", "Bash(git push*)"])
        commit = ["Bash(git commit*)", "PowerShell(git commit*)", "Bash(git -C * commit*)", "PowerShell(git -C * commit*)"]
        if out["permissions"]["ask"] != commit + [rule.replace("commit", "push") for rule in commit]:
            problems.append("ask is not the union in order, in every form: " + str(out["permissions"]["ask"]))
        if out.get("model") != "opus" or out.get("env") != {"X": "1"}:
            problems.append("a key it was not given changed")
        if out["permissions"]["allow"] != ["Bash(ls)"]:
            problems.append("permissions.allow changed")
        if out["permissions"]["deny"] != ["Read(.env)", "Bash(rm -rf*)", "PowerShell(rm -rf*)"]:
            problems.append("deny is not the union in order: " + str(out["permissions"]["deny"]))
        if [g["hooks"][0]["command"] for g in out["hooks"]["Stop"]] != ["a", "b"]:
            problems.append("an existing Stop hook was dropped, or a group was added twice")
        if out["hooks"]["SessionStart"] != [b]:
            problems.append("a new event was not added")
        old, new = ({"matcher": "Bash", "hooks": [{"type": "command", "command": f"python {flags}x.py --stop"}]}
                    for flags in ("-B ", "-S -B "))
        merge(repo, {"PreToolUse": [old, b]})
        if merge(repo, {"PreToolUse": [new]})["hooks"]["PreToolUse"] != [new, b]:
            problems.append("a hook given new python flags was doubled or moved")
        check(repo, ["python t.py"], "kit")
        check(repo, ["python t.py", "python u.py"], "kit")
        listed = [line for line in (repo / CHECKS).read_text(encoding="utf-8").splitlines() if line[:1] not in "#"]
        if listed != ["python t.py", "python u.py"] or CHECKS not in (repo / PROTECTED).read_text(encoding="utf-8"):
            problems.append("check did not add each command once, or left the list unprotected: " + str(listed))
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
