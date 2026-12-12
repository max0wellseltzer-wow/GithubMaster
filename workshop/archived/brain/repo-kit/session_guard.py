"""Claude Code hook that keeps a new session from wasting tokens. Installed by repo-kit/setup_repo.py into
.claude/hooks/ of every repo that has no hook of its own for these events.

SessionStart (`--start`): prints three tips, the root README.md and the newest handoff note, so every session has
  read them without spending a tool call. Each is cut at CAP bytes.
PreToolUse (Read): refuses to read a file over BIG bytes whole; the session searches it or reads a part.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIG = 40_000
CAP = 3_000
HANDOFF_DIRS = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")
WHOLE_OK = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ipynb")
TIPS = ("Spend few tokens: a folder's README.md lists what is in it, so read that, then only the file you need. "
        "Search (Grep, or the graphify graph) before opening files. Read a big file in parts. Run the checks once, "
        "when the work is done, not after each edit.")


def clip(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    return text if len(text.encode("utf-8")) <= CAP else text[:CAP] + f"\n[cut at {CAP} bytes; the rest is in {path.name}]"


def start() -> int:
    out = [TIPS]
    if (ROOT / "README.md").is_file():
        out.append("\n--- README.md ---\n" + clip(ROOT / "README.md"))
    for folder in HANDOFF_DIRS:
        notes = sorted((ROOT / folder).glob("*.md")) if (ROOT / folder).is_dir() else []
        if notes:
            out.append(f"--- newest handoff: {folder}/{notes[-1].name} ---\n" + clip(notes[-1]))
            break
    print("\n".join(out))
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    if "--start" in sys.argv:
        return start()
    tool_input = event.get("tool_input") or {}
    try:
        target = Path(tool_input.get("file_path") or "").resolve()
        rel = target.relative_to(ROOT).as_posix()
    except (ValueError, OSError):
        return 0  # not a file in this repo
    size = target.stat().st_size if target.is_file() else 0
    if size <= BIG or tool_input.get("limit") or rel.lower().endswith(WHOLE_OK):
        return 0
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"{rel} is {size // 1000} KB, about {size // 4000}k tokens. Search it with Grep, "
                                    f"or Read it with offset and limit."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
