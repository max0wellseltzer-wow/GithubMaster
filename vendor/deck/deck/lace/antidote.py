"""antidote: an error seen before comes back with the fix that worked last time (immune memory for failures).

What it removes: the turns a session spends rediscovering a fix another session (or this one, earlier) already found:
reading the traceback again, opening files to guess the cause, trying the wrong fix first.

How: every failure (post_fail, or a Bash output with an error line) is reduced to a fingerprint (common.fingerprint:
the error's shape with paths, numbers and quotes taken out). A shared table keeps fingerprint -> command shape, first
seen, count, error line. While a fingerprint is open in a session, the files the session edits are noted. When the same
command later passes with no error in its output, the edited files are kept as that fingerprint's fix. When a known
fingerprint shows up again (any session), the model is told once per session: seen N times, last fixed by editing
these files.

Source: fix reuse from history, as in Getafix (Bader et al., "Getafix: Learning to Fix Bugs Automatically", OOPSLA
2019, https://arxiv.org/abs/1902.06111), here at the level of "which files", not patches.

Escape: the text is a hint only; the model may ignore it. Off with `deck lace off antidote`.
Risk: two different errors with the same shape share a fingerprint, so the hint may point at the wrong files.
"""
import os
import time

from . import common, path

NAME = "antidote"
ABOUT = "an error seen before is shown with the files whose edit fixed it last time"
TABLE = "antidote.json"
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
KEEP = 500


def norm(cmd: str) -> str:
    """The command with its noise out: a check's core, or the command without `cd X &&` and extra spaces."""
    cmd = common.FRESH.sub(" ", " " + cmd).strip()
    return common.check_core(cmd) or " ".join(common.strip_cd(cmd)[1].split())[:300]


def _rel(f: str, cwd: str) -> str:
    try:
        if cwd and os.path.isabs(f) and os.path.commonpath([os.path.abspath(f), os.path.abspath(cwd)]) == \
                os.path.abspath(cwd):
            return os.path.relpath(f, cwd).replace("\\", "/")
    except ValueError:
        pass
    return f.replace("\\", "/")


def _table() -> dict:
    t = common.load(TABLE, {})
    return t if isinstance(t, dict) else {}


def _save_table(t: dict) -> None:
    if len(t) > KEEP:
        for k in sorted(t, key=lambda k: t[k].get("last", 0))[:len(t) - KEEP]:
            t.pop(k, None)
    common.save(TABLE, t)


def _hint(row: dict) -> str:
    n = row.get("count", 0)
    fixes = row.get("fixes") or []
    if fixes:
        f = fixes[-1]
        how = (f"last fixed by editing {', '.join(f.get('files', [])[:6])} (session {f.get('sid', '?')[:8]}, "
               f"{f.get('date', '?')})")
    else:
        how = "no fix recorded yet"
    return (f"deck antidote: this error was seen {n}× before; {how}. error: {row.get('line', '')}\n"
            "(A hint from past runs; ignore it if it does not fit.)")


def _failed(ev, text: str):
    fp = common.fingerprint(text)
    if not fp:
        return None
    now = time.time()
    cmd = ev.cmd
    t = _table()
    row = t.get(fp) or {"shape": norm(cmd) if cmd else common.shape(ev.tool, ev.inp), "first": now, "count": 0,
                        "line": common.error_line(text) or text.strip().splitlines()[-1][:200], "sids": []}
    seen_before = row["count"] > 0
    other = any(s != ev.sid[:12] for s in row.get("sids", []))
    row["count"] += 1
    row["last"] = now
    row["line"] = common.error_line(text) or row.get("line", "")
    sids = [s for s in row.get("sids", []) if s != ev.sid[:12]] + [ev.sid[:12]]
    row["sids"] = sids[-10:]
    t[fp] = row
    _save_table(t)
    s = common.sess_load(ev.sid, NAME)
    if cmd:
        s.setdefault("open", {}).setdefault(fp, {"cmd": norm(cmd), "edits": [], "t": now})
    out = None
    told = s.setdefault("told", [])
    # Same-session repeats with no fix are the supervisor's job; this brace speaks when there is memory to give.
    if seen_before and (row.get("fixes") or other) and fp not in told:
        told.append(fp)
        out = {"context": _hint(row)}
    common.sess_save(ev.sid, NAME, s)
    return out


def _passed(ev) -> None:
    s = common.sess_load(ev.sid, NAME)
    opened = s.get("open") or {}
    n = norm(ev.cmd)
    done = [fp for fp, o in opened.items() if o.get("cmd") == n]
    if not done:
        return
    t = _table()
    for fp in done:
        o = opened.pop(fp)
        if o.get("edits") and fp in t:
            fixes = t[fp].setdefault("fixes", [])
            fixes.append({"files": o["edits"][:12], "sid": ev.sid[:12], "date": time.strftime("%Y-%m-%d"),
                          "cmd": n})
            t[fp]["fixes"] = fixes[-8:]
    _save_table(t)
    common.sess_save(ev.sid, NAME, s)


def post_tool(ev):
    if ev.tool in EDITS:
        f = str(ev.inp.get("file_path") or ev.inp.get("notebook_path") or "")
        if not f:
            return None
        s = common.sess_load(ev.sid, NAME)
        opened = s.get("open") or {}
        if not opened:
            return None
        rel = _rel(f, ev.cwd)
        for o in opened.values():
            if rel not in o.setdefault("edits", []):
                o["edits"].append(rel)
        common.sess_save(ev.sid, NAME, s)
        return None
    if ev.tool not in ("Bash", "PowerShell") or not ev.cmd:
        return None
    text = ev.text_out()
    if common.fingerprint(text):
        return _failed(ev, text)
    _passed(ev)
    return None


def post_fail(ev):
    return _failed(ev, ev.text_out())


def cli(args: list) -> int:
    t = _table()
    if not t:
        print("no error fingerprints kept yet")
        return 0
    top = int(args[0]) if args and args[0].isdigit() else 10
    rows = sorted(t.items(), key=lambda kv: -kv[1].get("count", 0))[:top]
    print(f"{len(t)} fingerprints in {path(TABLE)}; top {len(rows)}:")
    for fp, r in rows:
        print(f"  {fp[:8]} {r.get('count', 0)}× `{r.get('shape', '')[:60]}`: {r.get('line', '')[:90]}")
        for f in (r.get("fixes") or [])[-2:]:
            print(f"      fixed {f.get('date', '?')} by {', '.join(f.get('files', [])[:6])} "
                  f"(session {f.get('sid', '?')[:8]})")
    return 0
