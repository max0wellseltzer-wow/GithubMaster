"""What sessions published: every artifact and Claude Doc a session made or changed, with its link, kept by code.

Artifacts and Claude Docs are MCP tools the session calls (mcp__<server>__<tool>); Deck cannot reach them itself, but
its PostToolUse hook sees each call and its answer. A call to an artifact or docs server's publishing tool appends one
line to DECK_HOME/published.jsonl: time, session, tool, title, and the links in the answer. `deck published [WORDS]`
lists them, newest first, so a later session finds the page instead of making a second one.
No Deck imports: the fast hook path loads it too.
"""
import json
import os
import re
import sys
import time

# The publishing tools of the artifact and docs servers this project's sessions have (2026-12-07): claude-artifacts
# (publish_version, publish_files, edit_version), Claude_Docs (batch, update), remote-devices (create_artifact,
# update_artifact). Matched by name, so a server under another prefix still counts.
SERVER = re.compile(r"artifact|docs", re.I)
TOOLS = {"publish_version", "publish_files", "edit_version", "create_artifact", "update_artifact", "batch", "update",
         "create"}
URL = re.compile(r"https://[^\s\"'<>)\]}\\]+")


def _home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def path() -> str:
    return os.path.join(_home(), "published.jsonl")


def is_publish(tool: str) -> bool:
    parts = (tool or "").split("__")
    return len(parts) >= 3 and parts[0] == "mcp" and bool(SERVER.search(parts[1])) and parts[-1] in TOOLS


def _text(x) -> str:
    try:
        return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(x)


def record(sid: str, tool: str, inp, resp) -> dict | None:
    """One line for a publishing call; None for any other call or one with no link and no title."""
    if not is_publish(tool):
        return None
    inp = inp if isinstance(inp, dict) else {}
    title = inp.get("title") if isinstance(inp.get("title"), str) else ""
    urls = list(dict.fromkeys(u.rstrip(".,;") for u in URL.findall(_text(resp))))[:5]
    if not urls and not title:
        return None
    e = {"t": round(time.time(), 3), "sid": (sid or "")[:8], "tool": tool, "title": title[:200], "urls": urls}
    try:
        os.makedirs(_home(), exist_ok=True)
        with open(path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    except OSError:
        return None
    return e


def read(words: str = "", limit: int = 20) -> list:
    """Newest first; WORDS: every word in the title, tool or links."""
    try:
        with open(path(), encoding="utf-8", errors="replace") as f:
            rows = [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError):
        return []
    ws = [w.lower() for w in (words or "").split()]
    hit = [r for r in rows if all(w in (r.get("title", "") + " " + r.get("tool", "") + " " +
                                       " ".join(r.get("urls") or [])).lower() for w in ws)]
    return list(reversed(hit))[:limit]


def lines(words: str = "", limit: int = 20) -> str:
    rows = read(words, limit)
    if not rows:
        return "nothing published yet" + (f" matching {words!r}" if words else "") + f" ({path()})"
    out = []
    for r in rows:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(r.get("t", 0)))
        kind = "doc" if "docs" in r.get("tool", "").lower() else "artifact"
        out.append(f"{when} {kind:8} {r.get('title') or '(no title)'}  {' '.join(r.get('urls') or []) or '-'}"
                   f"  [{r.get('sid', '')}]")
    return "\n".join(out)


if __name__ == "__main__":
    print(lines(" ".join(sys.argv[1:])))
