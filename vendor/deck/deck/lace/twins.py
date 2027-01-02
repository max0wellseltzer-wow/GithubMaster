"""twins: a Read of a file whose bytes are the same as another file already read in this context is refused once.

Removes the twin read: folders of notes, uploads and copies hold the same file under two names ("X.md", "X 2.md",
"X (1).md"); the model reads both and pays for the same bytes twice. residency catches the same path read again; this
catches the same bytes under another path.

Source: Max's MASTER_DOCUMENTATION_INDEX (one AUTHORITATIVE copy, the rest SUPERSEDED or duplicate) and
HOW_TO_CREATE_STATE_PACKETS sec. 6; content-addressed storage (one blob per hash). Per session: sha1 of each Read's
file -> its path. A Read of another path with the same sha1, at least setting min_bytes (2000), is refused once.

Escape: repeat the call (each path is refused once per context), or give an offset. A /clear or compaction forgets.
"""
import hashlib
import os

from . import common, setting
from .residency import _file

NAME = "twins"
ABOUT = "a Read of a file with the same bytes as one already read in this context is refused once"
MAX_HASH = 4_000_000


def _sha(f: str) -> tuple:
    try:
        n = os.path.getsize(f)
        if n > MAX_HASH or n < int(setting(NAME, "min_bytes", 2000)):
            return "", n
        with open(f, "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest(), n
    except OSError:
        return "", 0


def _load(sid: str) -> dict:
    s = common.sess_load(sid, NAME)
    s.setdefault("by_sha", {})
    s.setdefault("told", [])
    return s


def pre_tool(ev):
    if ev.tool != "Read" or ev.inp.get("offset") or ev.inp.get("pages"):
        return None
    f = _file(ev.inp, ev.cwd)
    if not f:
        return None
    s = _load(ev.sid)
    if not s["by_sha"] or f in s["told"]:
        return None
    sha, n = _sha(f)
    first = s["by_sha"].get(sha) if sha else None
    if not first or first == f:
        return None
    s["told"].append(f)
    common.sess_save(ev.sid, NAME, s)
    return {"deny": f"same bytes as {first}, which you already read in this context ({n} bytes); "
                    "nothing new here (to read it anyway: repeat the call)"}


def post_tool(ev):
    if ev.tool != "Read" or ev.inp.get("offset") or ev.inp.get("limit") or ev.inp.get("pages"):
        return None
    f = _file(ev.inp, ev.cwd)
    sha, _ = _sha(f) if f else ("", 0)
    if sha:
        s = _load(ev.sid)
        s["by_sha"].setdefault(sha, f)
        if len(s["by_sha"]) > 500:
            for k in list(s["by_sha"])[:len(s["by_sha"]) - 500]:
                s["by_sha"].pop(k, None)
        common.sess_save(ev.sid, NAME, s)
    return None


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})


def session_start(ev):
    if ev.data.get("source") in ("clear", "compact"):
        forget(ev.sid)
    return None


def compact(ev):
    forget(ev.sid)
    return None


def cli(args: list) -> int:
    if not args:
        print("usage: deck lace twins SESSION_ID   (the files that session read, by content)")
        return 2
    s = _load(args[0])
    print(f"{len(s['by_sha'])} distinct files read, {len(s['told'])} twin reads refused")
    for f in s["told"][-20:]:
        print("  refused:", f)
    return 0
