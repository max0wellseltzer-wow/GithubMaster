"""PostToolUse hook: counts edits per file, so a session can be told which files it keeps changing."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # installed as <repo>/.claude/hooks/edit_counter.py
STATE = ROOT / ".claude" / "edit-counts.json"


def main() -> int:
    event = json.loads(sys.stdin.read() or "{}")
    path = (event.get("tool_input") or {}).get("file_path")
    if not path:
        return 0
    counts = json.loads(STATE.read_text()) if STATE.is_file() else {}
    counts[path] = counts.get(path, 0) + 1
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
