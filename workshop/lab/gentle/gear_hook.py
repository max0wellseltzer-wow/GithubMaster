"""The gearbox hook (gear.py): a PreToolUse hook that tries to change a running session's effort level.

    python gear_hook.py <after> <level>

At every tool call it writes down the effort level the session reports to its hooks ($CLAUDE_EFFORT) in a file
beside the session's folder (<folder>.gear, outside what the session works in). At tool call number <after> it
rewrites the project's .claude/settings.json so that effortLevel is <level>. It says nothing to the session and
never stops a call. Whether the running session takes the new level is what gear.py measures."""
import json
import os
import sys
from pathlib import Path


def main() -> int:
    try:
        sent = json.load(sys.stdin)
        after, level = int(sys.argv[1]), sys.argv[2]
    except (ValueError, IndexError):
        return 0
    folder = Path(sent.get("cwd") or ".").resolve()
    seen = folder.with_name(folder.name + ".gear")
    with seen.open("a", encoding="utf-8") as out:
        out.write((os.environ.get("CLAUDE_EFFORT") or "?") + "\n")
    if len(seen.read_text(encoding="utf-8").splitlines()) == after:
        (folder / ".claude").mkdir(exist_ok=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps({"effortLevel": level}) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
