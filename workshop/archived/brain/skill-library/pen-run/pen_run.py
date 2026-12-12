"""pen_run - run ONE command under the writer pen: claim (gated on its exit code), run with no shell and a timeout,
release with the claim id in a `finally` block, print a receipt (backs the pen-run skill).

    python pen_run.py --label "max-a1 rebuild pages" [--timeout 600] [--cwd DIR] -- python -m tv_screener.pages
    python pen_run.py --pen-cmd "python fake_pen.py" --pen-cwd TMP --label x -- python -c "print(1)"
    python pen_run.py --selftest

Pen CLI: `--pen-cmd` (default `python -m tv_core.writer`, with this interpreter) run in `--pen-cwd` (default: the
AUTOTRADE_ROOT env var, else the Autotrade folder at the home drive's root). Contract with the pen CLI:
`claim LABEL` exits 0 and prints `claim id: <id>`; `release <id>`; `status`. Never passes --force, ever.

Exit codes: the command's own exit code; 124 timeout; 130 Ctrl-C; 3 pen refused (a peer holds it - the holder is
printed, nothing ran); 4 claim printed no claim id (nothing ran; release it by hand); 2 bad args.
"""
from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

CLAIM_ID = re.compile(r"claim id:\s*([0-9A-Za-z_-]+)")


def default_pen_cwd() -> Path:
    env = os.environ.get("AUTOTRADE_ROOT")
    return Path(env) if env else Path(Path.home().anchor) / "Autotrade"


def default_pen_cmd() -> list:
    return [sys.executable, "-m", "tv_core.writer"]


def split_cmd(s) -> list:
    """A pen command given as a list or as one string (Windows backslashes survive; quotes are stripped)."""
    if isinstance(s, (list, tuple)):
        return list(s)
    return [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in "\"'" else t
            for t in shlex.split(s, posix=False)]


def _pen(pen_cmd: list, pen_cwd: Path, *args: str, timeout: float = 60) -> subprocess.CompletedProcess:
    assert "--force" not in args, "pen-run never forces the pen"
    try:
        return subprocess.run([*pen_cmd, *args], cwd=str(pen_cwd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as ex:
        return subprocess.CompletedProcess([*pen_cmd, *args], 99, "", f"pen CLI failed: {ex}")


def claim(label: str, pen_cmd=None, pen_cwd=None) -> dict:
    """{"ok", "claim_id", "holder", "out"}. ok only when the claim exited 0 AND printed a claim id."""
    pen_cmd, pen_cwd = split_cmd(pen_cmd) if pen_cmd else default_pen_cmd(), Path(pen_cwd or default_pen_cwd())
    r = _pen(pen_cmd, pen_cwd, "claim", label)
    out = (r.stdout + r.stderr).strip()
    if r.returncode != 0:
        st = _pen(pen_cmd, pen_cwd, "status")
        return {"ok": False, "claim_id": None, "holder": (st.stdout + st.stderr).strip() or "UNKNOWN", "out": out,
                "code": 3}
    m = CLAIM_ID.search(out)
    if not m:
        return {"ok": False, "claim_id": None, "holder": None, "out": out, "code": 4}
    return {"ok": True, "claim_id": m.group(1), "holder": None, "out": out, "code": 0}


def release(claim_id: str, pen_cmd=None, pen_cwd=None) -> dict:
    pen_cmd, pen_cwd = split_cmd(pen_cmd) if pen_cmd else default_pen_cmd(), Path(pen_cwd or default_pen_cwd())
    r = _pen(pen_cmd, pen_cwd, "release", claim_id)
    return {"ok": r.returncode == 0, "out": (r.stdout + r.stderr).strip()}


def _run(cmd: list, timeout: float, cwd) -> int:
    return subprocess.run(cmd, shell=False, timeout=timeout, cwd=cwd).returncode


def pen_run(cmd: list, label: str, pen_cmd=None, pen_cwd=None, timeout: float = 600, cwd=None, runner=None,
            out=print) -> dict:
    """Claim -> run -> release-in-finally. Returns the receipt dict. runner(cmd, timeout, cwd) -> exit code."""
    if not cmd or not all(isinstance(c, str) and c for c in cmd):
        raise ValueError("pen-run needs a non-empty command")
    if not label or not label.strip():
        raise ValueError("pen-run needs a --label naming the work")
    rec = {"command": cmd, "label": label, "claim_id": None, "exit": None, "seconds": 0.0, "released": False,
           "note": ""}
    c = claim(label, pen_cmd, pen_cwd)
    if not c["ok"]:
        rec["exit"] = c["code"]
        if c["code"] == 3:
            rec["note"] = f"REFUSED - a peer holds the pen; nothing ran. Holder: {c['holder']}"
        else:
            rec["note"] = f"claim printed no claim id; nothing ran; release it by hand. Claim said: {c['out']}"
        out(rec["note"])
        return rec
    rec["claim_id"] = c["claim_id"]
    t0 = time.monotonic()
    try:
        rec["exit"] = (runner or _run)(cmd, timeout, cwd)
    except subprocess.TimeoutExpired:
        rec["exit"], rec["note"] = 124, f"timed out after {timeout}s"
    except KeyboardInterrupt:
        rec["exit"], rec["note"] = 130, "interrupted (Ctrl-C)"
    except OSError as ex:
        rec["exit"], rec["note"] = 127, f"could not start: {ex}"
    finally:
        rec["seconds"] = round(time.monotonic() - t0, 2)
        rel = release(rec["claim_id"], pen_cmd, pen_cwd)
        rec["released"] = rel["ok"]
        if not rel["ok"]:
            rec["note"] = (rec["note"] + "; " if rec["note"] else "") + f"RELEASE FAILED - pen may still be held: {rel['out']}"
    return rec


def receipt(rec: dict) -> str:
    return (f"pen-run receipt: command={' '.join(rec['command'])!r} exit={rec['exit']} seconds={rec['seconds']} "
            f"claim_id={rec['claim_id']} released={rec['released']}" + (f" note={rec['note']}" if rec["note"] else ""))


FAKE_PEN = r'''
import json, os, secrets, sys
from pathlib import Path
f = Path(os.environ.get("FAKE_PEN_FILE") or Path(__file__).with_name("pen.json"))
st = json.loads(f.read_text()) if f.exists() else {"held": None, "log": []}
st["log"].append(sys.argv[1:])
def save(): f.write_text(json.dumps(st))
cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
code = 0
if "--force" in sys.argv:
    code = 9
elif cmd == "claim":
    if st["held"]:
        print("refused: the pen is held by " + repr(st["held"]["label"]), file=sys.stderr); code = 1
    else:
        cid = secrets.token_hex(8); st["held"] = {"label": sys.argv[2], "id": cid}
        print("pen claimed: " + sys.argv[2]); print("claim id: " + cid)
elif cmd == "release":
    if st["held"] and len(sys.argv) > 2 and sys.argv[2] == st["held"]["id"]:
        st["held"] = None; print("pen released")
    else:
        print("refused: id does not match", file=sys.stderr); code = 1
elif cmd == "status":
    print("Writer: " + (st["held"]["label"] if st["held"] else "NONE"))
save(); sys.exit(code)
'''


def write_fake_pen(d: Path) -> list:
    """Write the fake pen into d and return its --pen-cmd (also used by the skills-land selftest)."""
    (d / "fake_pen.py").write_text(FAKE_PEN, encoding="utf-8")
    return [sys.executable, "-B", str(d / "fake_pen.py")]


def _selftest() -> bool:
    import json
    import shutil
    import tempfile
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="pen_run_"))
    quiet = lambda *_: None  # noqa: E731
    try:
        pen = write_fake_pen(tmp)
        state = lambda: json.loads((tmp / "pen.json").read_text())  # noqa: E731
        kw = dict(pen_cmd=pen, pen_cwd=tmp, out=quiet)
        mark = tmp / "ran.txt"
        r = pen_run([sys.executable, "-c", f"open(r'{mark}','w').write('x')"], "t happy", **kw)
        ok["happy path - claims, runs, releases with the claim id, exit 0"] = (
            r["exit"] == 0 and r["released"] and mark.exists() and state()["held"] is None
            and ["release", r["claim_id"]] in state()["log"])
        r = pen_run([sys.executable, "-c", "import sys; sys.exit(7)"], "t fail", **kw)
        ok["a failing command keeps its exit code (7) and the pen is still released"] = (
            r["exit"] == 7 and r["released"] and state()["held"] is None)
        r = pen_run([sys.executable, "-c", "import time; time.sleep(20)"], "t slow", timeout=1, **kw)
        ok["a timeout exits 124 and releases"] = r["exit"] == 124 and r["released"] and state()["held"] is None

        def ctrl_c(*_):
            raise KeyboardInterrupt
        r = pen_run(["anything"], "t ctrl-c", runner=ctrl_c, **kw)
        ok["Ctrl-C (KeyboardInterrupt) exits 130 and releases in finally"] = (
            r["exit"] == 130 and r["released"] and state()["held"] is None)
        s = state()
        s["held"] = {"label": "max-a1 peer landing", "id": "peerid"}
        (tmp / "pen.json").write_text(json.dumps(s))
        mark2 = tmp / "ran2.txt"
        r = pen_run([sys.executable, "-c", f"open(r'{mark2}','w').write('x')"], "t blocked", **kw)
        ok["planted peer holder - refuses (3), names the holder, runs nothing, peer still holds"] = (
            r["exit"] == 3 and "max-a1 peer landing" in r["note"] and not mark2.exists()
            and state()["held"]["label"] == "max-a1 peer landing")
        ok["never sends --force to the pen (whole fake-pen call log)"] = not any(
            "--force" in a for a in state()["log"])
        bad = 0
        for c, lab in (([], "x"), (["echo"], "  ")):
            try:
                pen_run(c, lab, **kw)
            except ValueError:
                bad += 1
        ok["planted bad input (empty command, blank label) is rejected before any claim"] = (
            bad == 2 and state()["held"]["label"] == "max-a1 peer landing")
        p = subprocess.run([sys.executable, "-B", str(Path(__file__)), "--pen-cmd", " ".join(f'"{x}"' for x in pen),
                            "--pen-cwd", str(tmp), "--label", "t cli", "--", sys.executable, "-c", "print(1)"],
                           capture_output=True, text=True, cwd=str(tmp))
        ok["CLI refuses while held and prints the holder"] = p.returncode == 3 and "max-a1 peer landing" in p.stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if "--" not in argv:
        print("usage: pen_run.py --label L [--timeout S] [--cwd D] [--pen-cmd C] [--pen-cwd D] -- command ...",
              file=sys.stderr)
        return 2
    i = argv.index("--")
    opts, cmd = argv[:i], argv[i + 1:]
    a = {"--label": "", "--timeout": "600", "--cwd": None, "--pen-cmd": None, "--pen-cwd": None}
    it = iter(opts)
    for x in it:
        if x not in a:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
        a[x] = next(it, "")
    try:
        rec = pen_run(cmd, a["--label"], a["--pen-cmd"], a["--pen-cwd"], float(a["--timeout"]), a["--cwd"])
    except ValueError as ex:
        print(f"bad args: {ex}", file=sys.stderr)
        return 2
    print(receipt(rec))
    return int(rec["exit"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
