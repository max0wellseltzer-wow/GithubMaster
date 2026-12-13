"""The gearbox hook (gear.py): a PreToolUse hook that tries to change a running session's effort level.

    python gear_hook.py <after> <level>

At every tool call it writes down the effort level the session reports to its hooks ($CLAUDE_EFFORT) in a file
beside the session's folder (<folder>.gear, outside what the session works in). From tool call number <after> on it
makes the project's .claude/settings.json say that effortLevel is <level>, and the first time writes down which
call that was and what the file said before (<folder>.gear-at). It says nothing to the session and never stops
a call. Whether the running session takes the new level is what gear.py measures."""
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
    # The project's folder, not the folder the call happens to run in: a session that had moved into a subfolder
    # got its count and its rewrite there, and the project's own settings stayed as they were (found 2026-12-11).
    folder = Path(os.environ.get("CLAUDE_PROJECT_DIR") or sent.get("cwd") or ".").resolve()
    seen = folder.with_name(folder.name + ".gear")
    with seen.open("a", encoding="utf-8") as out:
        out.write((os.environ.get("CLAUDE_EFFORT") or "?") + "\n")
    settings, wanted = folder / ".claude" / "settings.json", json.dumps({"effortLevel": level}) + "\n"
    # From call <after> on, and only when the file does not hold it yet. Until 2026-12-11 the rewrite was made at
    # exactly call <after>: two calls asked for in one request run their hooks together, both could count past
    # it, and then nothing was rewritten at all.
    calls, reached = len(seen.read_text(encoding="utf-8").splitlines()), folder.with_name(folder.name + ".gear-at")
    if calls >= after:
        try:
            was = json.loads(settings.read_text(encoding="utf-8")).get("effortLevel") or "nothing"
        except (OSError, ValueError):
            was = "nothing"
        if not reached.is_file():           # the proof gear.py keeps: the call it was, and what the file said before it
            reached.write_text(f"{calls} {was}\n", encoding="utf-8")
        if was != level:
            settings.parent.mkdir(exist_ok=True)
            settings.write_text(wanted, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
