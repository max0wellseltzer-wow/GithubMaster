"""Add hooks and deny rules to a repo's .claude/settings.json without removing anything.

Every guard and kit writes settings through this, so pieces can be stacked in any order:
a piece only ever adds its own entries, and an entry already there is not added twice.
Keys it is not given are left exactly as they were.

    import settings_merge
    settings_merge.merge(repo, hooks={"Stop": [group, ...]}, deny=["Bash(rm -rf*)"])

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


def selftest() -> int:
    import tempfile

    problems = []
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
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SETTINGS MERGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
