"""The part of deck/lace/common.py that gauge and editfix use: a small JSON memory per session (what was refused
once, so the same call again goes through). Kept in CLAUDE_PLUGIN_DATA when Claude Code gives it, else the temp
folder."""
import json
import os
import tempfile


def _path(sid: str, name: str) -> str:
    base = os.environ.get("EDIT_GUARD_HOME") or os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(
        tempfile.gettempdir(), "edit-guard")
    os.makedirs(os.path.join(base, "sess"), exist_ok=True)
    safe = "".join(c for c in (sid or "none")[:36] if c.isalnum() or c in "-_") or "none"
    return os.path.join(base, "sess", f"{safe}.{name}.json")


def sess_load(sid: str, name: str) -> dict:
    try:
        with open(_path(sid, name), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sess_save(sid: str, name: str, d: dict) -> None:
    try:
        p = _path(sid, name)
        tmp = p + f".{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, p)
    except OSError:
        pass
