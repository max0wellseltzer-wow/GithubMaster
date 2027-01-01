"""residency: a file the model read in this context, unchanged since, is not read again.

Removes the re-read turn: the model reads the same file (same range) a second time although the bytes are still in
its context and on disk nothing changed. Deterministic read/edit/run ledgers cut agent cost about 29% (Ledger,
arXiv 2608.00808).

Source: a TLB with a dirty bit. The TLB remembers which pages are resident so the lookup is skipped; the dirty bit
says a page changed and must be written back. Here: per session, each Read (file, offset, limit) -> (sha1 of the
file's bytes, call number). A repeat read of an unchanged file that was big enough (setting min_bytes, 3000) and
recent enough (fewer than setting max_age_calls, 60, tool calls ago) is refused. A changed file goes through with a
note that it changed (line count delta). A /clear, a compaction or a new context forgets everything.

Escape: give an offset (a different range), or repeat the call: each (file, range) is refused once per context.
Risk: the model may have lost the text in its own context (a summarised turn) without a compaction event; the
repeat goes through, so the cost is one turn at most.
"""
import hashlib
import os

from . import common, setting

NAME = "residency"
ABOUT = "a repeat Read of an unchanged file still in context is refused once (TLB + dirty bit)"
MAX_HASH = 20_000_000


def _file(inp: dict, cwd: str) -> str:
    p = str(inp.get("file_path") or "")
    if not p:
        return ""
    p = os.path.expanduser(p)
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(cwd or ".", p))


def _rkey(f: str, inp: dict) -> str:
    return "\0".join([f, str(inp.get("offset") or ""), str(inp.get("limit") or ""), str(inp.get("pages") or "")])


def _sig(f: str) -> tuple:
    """(sha1, size, lines) of the file's bytes now; ("", 0, 0) when it cannot be read."""
    try:
        if os.path.getsize(f) > MAX_HASH:
            return "", 0, 0
        with open(f, "rb") as fh:
            b = fh.read()
    except OSError:
        return "", 0, 0
    return hashlib.sha1(b).hexdigest(), len(b), b.count(b"\n")


def _load(sid: str) -> dict:
    s = common.sess_load(sid, NAME)
    s.setdefault("n", 0)
    s.setdefault("reads", {})
    s.setdefault("told", [])
    return s


def pre_tool(ev):
    if ev.tool != "Read":
        return None
    f = _file(ev.inp, ev.cwd)
    if not f:
        return None
    s = _load(ev.sid)
    key = _rkey(f, ev.inp)
    r = s["reads"].get(key)
    if not r:
        return None
    sha, size, lines = _sig(f)
    if not sha:
        return None
    ago = s["n"] - int(r.get("n", 0))
    if sha != r.get("sha"):
        d = lines - int(r.get("lines", 0))
        return {"context": f"deck residency: {os.path.basename(f)} changed since your read {ago} calls ago "
                           f"({'+' if d >= 0 else ''}{d} lines); read this copy, not the earlier one."}
    if key in s["told"]:
        return None  # refused once already: this repeat is on purpose
    if int(r.get("bytes", 0)) < int(setting(NAME, "min_bytes", 3000)):
        return None
    if ago >= int(setting(NAME, "max_age_calls", 60)):
        return None
    s["told"].append(key)
    common.sess_save(ev.sid, NAME, s)
    return {"deny": f"unchanged since your read {ago} calls ago; it is still in your context "
                    "(to read it again anyway: give an offset, or repeat the call)"}


def _count(ev):
    s = _load(ev.sid)
    s["n"] += 1
    if ev.tool == "Read" and ev.event == "post-tool":
        f = _file(ev.inp, ev.cwd)
        sha, size, lines = _sig(f) if f else ("", 0, 0)
        if sha:
            shown = len(ev.text_out().encode("utf-8", "replace")) or size
            s["reads"][_rkey(f, ev.inp)] = {"sha": sha, "n": s["n"], "bytes": shown, "lines": lines}
            if len(s["reads"]) > 400:
                for k in sorted(s["reads"], key=lambda k: s["reads"][k]["n"])[:len(s["reads"]) - 400]:
                    s["reads"].pop(k, None)
    common.sess_save(ev.sid, NAME, s)
    return None


def post_tool(ev):
    return _count(ev)


def post_fail(ev):
    return _count(ev)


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
        print("usage: deck lace residency SESSION_ID   (what Deck believes that session's context holds)")
        return 2
    s = _load(args[0])
    print(f"{len(s['reads'])} reads held, {s['n']} calls counted, {len(s['told'])} repeats refused")
    for k, r in sorted(s["reads"].items(), key=lambda kv: -kv[1].get("n", 0))[:20]:
        f, off, lim, pages = k.split("\0")
        rng = f" [{off or 1}:{lim or 'end'}]" if off or lim else ""
        print(f"  call {r.get('n')}: {f}{rng} ({r.get('bytes')} bytes)")
    return 0
