"""cache.mcporder: Says once when the key order of the MCP server and settings files changes, since a reorder rewrites the prompt prefix.

    SessionStart hook:  python -S -B .claude/hooks/cache_mcporder.py --hook      one line on a change, silent otherwise
    python cache_mcporder.py --selftest

The files hashed are .mcp.json, .claude/settings.json and .claude/settings.local.json, when present. The hash is of the keys
in document order, every depth (a server's name, then its fields), so the same text with two servers swapped hashes
differently while a value edit does not. Each file's hash is kept in the git folder through hookkit (never tracked); the
first start only records them. A file that does not parse is skipped, silently.
Why: card 153 (bred from `cache.lint` x `json.skeleton`, crossover): lint hashes text; a reorder changes the prefix with no
text change in the value, so lint can miss it. Card kill test: dies if a planted reorder goes unseen in 3 of 10 files, or
if lint already reports it.
Cost every session: 0 at start unless changed; one hook run a start. Stdlib only. Measured: not measured.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILES = [".mcp.json", ".claude/settings.json", ".claude/settings.local.json"]
STATE = "cache-mcporder.json"


def key_order(node, path: str = "") -> list:
    """Every key, in document order, with its path: a reorder of keys changes this list, a value edit does not."""
    out = []
    if isinstance(node, dict):
        for key, value in node.items():
            out.append(f"{path}.{key}")
            out += key_order(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            out += key_order(value, f"{path}[{index}]")
    return out


def hashes(top: Path) -> dict:
    found = {}
    for name in FILES:
        path = top / name
        if not path.is_file():
            continue
        try:
            tree = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        found[name] = hashlib.sha256("\n".join(key_order(tree)).encode("utf-8")).hexdigest()
    return found


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    now, before = hashes(top), kit.load(top, STATE, {})
    kit.save(top, STATE, now)
    if not before:
        return None
    changed = sorted(name for name in now if name in before and now[name] != before[name])
    if not changed:
        return None
    return kit.context("SessionStart", f"cache.mcporder: key order changed in {', '.join(changed)}; the start prefix is rewritten")


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}
    mcp = top / ".mcp.json"
    bad = []
    mcp.write_text('{"mcpServers": {"alpha": {"command": "a"}, "beta": {"command": "b"}}}', encoding="utf-8")
    bad += ["the first start said something"] * (reply(ev) is not None)
    mcp.write_text('{"mcpServers": {"alpha": {"command": "a"}, "beta": {"command": "c"}}}', encoding="utf-8")
    bad += ["a value edit was reported as a reorder"] * (reply(ev) is not None)
    mcp.write_text('{"mcpServers": {"beta": {"command": "c"}, "alpha": {"command": "a"}}}', encoding="utf-8")
    got = reply(ev)
    text = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad += [f"a reorder said {text!r}, want the .mcp.json line"] * (".mcp.json" not in text)
    bad += ["an unchanged order was reported again"] * (reply(ev) is not None)
    mcp.write_text("{not json", encoding="utf-8")
    bad += ["an unreadable file was not silent"] * (reply(ev) is not None)
    return kit.report("cache.mcporder", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
