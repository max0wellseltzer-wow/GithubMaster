"""PreToolUse Bash hook, installed by rtk.base as .claude/hooks/rtk_guard.py. Standard library only.

Permission rules are written for the plain command: `Bash(git reset --hard*)`, `Bash(git commit:*)`. With
rtk on PATH the same command can be typed as `rtk git reset --hard`, which no such rule matches. This hook
reads the deny and ask rules in force when the command runs (the repo's settings, its local settings and
the user's), takes a leading `rtk` off each part of the command, and

    refuses        a part a deny rule covers
    asks Max       a part an ask rule covers, whether or not rtk rewrites it

It reads the rules at run time, so it does not matter which piece was installed first or what rule is
added later.
"""

from __future__ import annotations

import fnmatch
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # .claude/hooks/rtk_guard.py -> the repo root
SOURCES = [ROOT / ".claude/settings.json", ROOT / ".claude/settings.local.json", Path.home() / ".claude/settings.json"]


def rules(kind: str) -> list[str]:
    out = []
    for source in SOURCES:
        try:
            listed = json.loads(source.read_text(encoding="utf-8")).get("permissions", {}).get(kind, [])
        except (OSError, ValueError):
            continue
        out += [rule[5:-1].replace(":*", "*") for rule in listed if rule.startswith("Bash(") and rule.endswith(")")]
    return out


def parts(command: str) -> list[str]:
    return [re.sub(r"^rtk\s+", "", part.strip()) for part in re.split(r"&&|\|\||[;|\n]", command) if part.strip()]


def covered(command: str, kind: str) -> str:
    patterns = rules(kind)
    return next((part for part in parts(command) for pattern in patterns
                 if fnmatch.fnmatchcase(part, pattern) or fnmatch.fnmatchcase(part, pattern.rstrip("*").rstrip())), "")


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    command = str((event.get("tool_input") or {}).get("command") or "")
    if event.get("tool_name") != "Bash" or not command:
        return 0
    denied = covered(command, "deny") if re.search(r"(^|[;&|]\s*)rtk\s", command) else ""
    if denied:
        print(f"REFUSED: `{denied}` is denied in this repo, and putting `rtk` in front of it does not change that.",
              file=sys.stderr)
        return 2
    asked = covered(command, "ask")
    if asked:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "ask",
            "permissionDecisionReason": f"`{asked}` needs Max's yes (an ask rule covers it)."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
