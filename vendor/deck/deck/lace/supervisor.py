"""supervisor: a session that hits the same failure again and again without touching a new file is told to stop.

What it removes: the loop of retries a model falls into (run, same error, small tweak, run, same error...), each one a
full turn. After `max_repeats` (default 3) of one error fingerprint with no new file edited since its first time, the
model is told the approach is not working and Max gets a one-line note that the session is looping.

Source: Erlang/OTP supervisors, "let it crash" with restart intensity: a child that crashes more than MaxR times in
MaxT seconds is not restarted again; the failure is escalated
(https://www.erlang.org/doc/system/sup_princ.md). Here the escalation is to a step back, or to Max.

Escape: editing a file not edited before resets the count (it is a new approach); the text is advice, nothing is
refused. Knob: config "lace_supervisor": {"max_repeats": 3}.
Risk: a slow, legitimate fix in one file that fails the same way three times gets a needless nudge (once).
"""
import time

from . import common, path, setting

NAME = "supervisor"
ABOUT = "the same failure N times with no new file touched: the model is told to step back, the user is told it loops"
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
LOG = "supervisor.json"


def _seen(ev, text: str):
    fp = common.fingerprint(text)
    if not fp:
        return None
    s = common.sess_load(ev.sid, NAME)
    files = s.setdefault("files", [])
    row = s.setdefault("fps", {}).get(fp)
    if not row or row.get("files", 0) != len(files):  # first time, or a new file was touched: a fresh start
        row = {"n": 0, "files": len(files)}
    row["n"] += 1
    row["line"] = common.error_line(text) or text.strip().splitlines()[-1][:200]
    s["fps"][fp] = row
    fired = s.setdefault("fired", [])
    out = None
    try:
        cap = max(2, int(setting(NAME, "max_repeats", 3)))
    except (TypeError, ValueError):
        cap = 3
    if row["n"] >= cap and fp not in fired:
        fired.append(fp)
        out = {"context": (f"deck supervisor: the same failure {row['n']}× with no new file touched: this approach is "
                           "not working. Step back: re-read the error, try a different approach, or tell the user (a fresh "
                           f"session starts from `deck retire {ev.sid[:8] or 'SID'}`). error: {row['line']}"),
               "message": f"deck supervisor: session {ev.sid[:8]} is looping on: {row['line']}"}
        log = common.load(LOG, [])
        log = (log if isinstance(log, list) else []) + [
            {"t": time.time(), "sid": ev.sid[:12], "fp": fp, "n": row["n"], "line": row["line"],
             "cwd": ev.cwd}]
        common.save(LOG, log[-200:])
    common.sess_save(ev.sid, NAME, s)
    return out


def post_tool(ev):
    if ev.tool in EDITS:
        f = str(ev.inp.get("file_path") or ev.inp.get("notebook_path") or "")
        if not f:
            return None
        s = common.sess_load(ev.sid, NAME)
        files = s.setdefault("files", [])
        if f not in files:
            files.append(f)
            common.sess_save(ev.sid, NAME, s)
        return None
    if ev.tool in ("Bash", "PowerShell"):
        return _seen(ev, ev.text_out())
    return None


def post_fail(ev):
    return _seen(ev, ev.text_out())


def cli(args: list) -> int:
    log = common.load(LOG, [])
    if not isinstance(log, list) or not log:
        print("no loops seen")
        return 0
    n = int(args[0]) if args and args[0].isdigit() else 10
    print(f"{len(log)} loops seen ({path(LOG)}); last {min(n, len(log))}:")
    for r in log[-n:]:
        print(f"  {time.strftime('%m-%d %H:%M', time.localtime(r.get('t', 0)))} session {r.get('sid', '')[:8]} "
              f"{r.get('n')}×: {r.get('line', '')[:100]}")
    return 0
