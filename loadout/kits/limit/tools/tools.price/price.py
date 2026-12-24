"""price: prints the bytes each configured tool entry costs in a workspace's settings, biggest first, with the sum.

    python -S -B .claude/hooks/price.py [repo]
    python price.py --selftest

Card 233, bred from tools.core x context-audit (heterosis). Reads <repo>/.claude/settings.json and prints one row per
entry: each MCP server (mcp:<name>), each hook group (hook:<event>:<matcher>), and each allow, deny and ask rule. A row's
bytes are the length of that entry's JSON. The sum is the total. This counts the settings text the workspace carries,
not the schema the model is sent; the two are not the same number. Prints nothing when the file is missing or holds
no entries.
Cost at start: 0; it runs only when called.
Measured: not measured.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


def entries(settings: dict) -> list:
    """(label, bytes) for each configured entry, in file order."""
    rows = [(f"mcp:{name}", spec) for name, spec in (settings.get("mcpServers") or {}).items()]
    for event, groups in (settings.get("hooks") or {}).items():
        for group in groups if isinstance(groups, list) else []:
            matcher = group.get("matcher") if isinstance(group, dict) else None
            rows.append((f"hook:{event}:{matcher or '*'}", group))
    permissions = settings.get("permissions") or {}
    for kind in ("allow", "deny", "ask"):
        rows += [(f"{kind}:{rule}", rule) for rule in permissions.get(kind) or []]
    return [(label, len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")))
            for label, value in rows]


def main(repo: Path) -> int:
    path = Path(repo) / ".claude" / "settings.json"
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    rows = sorted(entries(settings), key=lambda row: (-row[1], row[0]))
    if not rows:
        return 0
    for label, size in rows:
        print(f"{size:>8}  {label}")
    print(f"{sum(size for _, size in rows):>8}  sum")
    return 0


def selftest() -> int:
    top = Path(tempfile.mkdtemp())
    (top / ".claude").mkdir()
    settings = {"mcpServers": {"big": {"command": "x" * 300}}, "permissions": {"deny": ["Read(**/*.map)"]},
                "hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": []}]}}
    (top / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    bad = []
    rows = entries(settings)
    bad += ["the MCP server is not the biggest entry"] * (max(rows, key=lambda row: row[1])[0] != "mcp:big")
    bad += ["a deny rule is missing"] * ("deny:Read(**/*.map)" not in dict(rows))
    bad += ["the hook group is not labelled by event and matcher"] * ("hook:PostToolUse:Bash" not in dict(rows))
    silent = Path(tempfile.mkdtemp())
    bad += ["a missing settings file printed rows"] * (main(silent) != 0)
    for item in bad:
        print("  " + item)
    print("PRICE FAILED" if bad else "PRICE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")))
