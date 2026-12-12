"""mise_en_place - run a Python script under an audit hook and list every ingredient it reached for that the recipe
did not declare: hidden file reads, undeclared writes and deletes, subprocesses and network connections.

[IMAGINED pitch] A cook lays out every ingredient before the heat goes on (mise en place). A recipe that reaches
into the pantry mid-cook has a hidden dependency - the dish cannot be reproduced from the card.
[REAL mechanism] Python's audit hooks (PEP 578, sys.addaudithook) raise an event for every open(), os.open,
os.listdir/scandir, os.remove/rename/mkdir, shutil.rmtree, subprocess.Popen, os.system and socket.connect. A child
interpreter installs a hook, runs the script (runpy), and streams the events to a log; the parent compares them with
the declared inputs and outputs (globs relative to --cwd) and reports:
  UNDECLARED READ    a data file read that is not a declared input (a test that quietly reads live data/)
  UNDECLARED WRITE   a write, delete, rename or mkdir outside the declared outputs
  SUBPROCESS / NETWORK  every child process and outbound connection
  code reads (.py under cwd) and the interpreter's own files (stdlib, site-packages, __pycache__) are listed apart /
  ignored, so the report is about data.

    python mise_en_place.py --reads "data/*.csv" --writes "out/*" -- script.py arg1 arg2
    python mise_en_place.py --reads "fixtures/**" -- -m pytest -q tests/test_x.py     (runs a module)
    python mise_en_place.py --selftest
Exit: 0 everything declared, 1 something undeclared (or a subprocess/network event), 2 bad input.
"""
from __future__ import annotations

import fnmatch
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

BOOT = r'''
import os, sys, json, runpy
_fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_APPEND)
_busy = [False]
_W = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
def _emit(kind, **kw):
    kw["kind"] = kind
    os.write(_fd, (json.dumps(kw, default=str) + "\n").encode("utf-8"))
def _hook(ev, args):
    if _busy[0]:
        return
    _busy[0] = True
    try:
        if ev == "open":
            p, mode, flags = (list(args) + [None, None, None])[:3]
            if isinstance(p, int):
                return
            if isinstance(p, bytes):
                p = p.decode("utf-8", "replace")
            w = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & _W)
            _emit("write" if w else "read", path=os.path.abspath(str(p)))
        elif ev in ("os.listdir", "os.scandir"):
            p = args[0] if args else "."
            _emit("list", path=os.path.abspath(str(p if p is not None else ".")))
        elif ev in ("os.remove", "os.rmdir", "os.mkdir", "shutil.rmtree", "os.truncate"):
            _emit("write", path=os.path.abspath(str(args[0])), op=ev)
        elif ev in ("os.rename", "shutil.move", "shutil.copyfile"):
            _emit("write", path=os.path.abspath(str(args[1])), op=ev, src=os.path.abspath(str(args[0])))
        elif ev in ("subprocess.Popen", "os.system", "os.posix_spawn", "os.startfile"):
            _emit("subprocess", what=str(args[1] if ev == "subprocess.Popen" and len(args) > 1 else args[0])[:200])
        elif ev == "socket.connect":
            _emit("network", address=str(args[1]))
    finally:
        _busy[0] = False
sys.addaudithook(_hook)
_argv = sys.argv[2:]
if _argv[0] == "-m":
    sys.argv = _argv[1:]
    sys.path.insert(0, os.getcwd())
    runpy.run_module(_argv[1], run_name="__main__", alter_sys=True)
else:
    sys.argv = _argv
    sys.path.insert(0, os.path.dirname(os.path.abspath(_argv[0])))
    runpy.run_path(_argv[0], run_name="__main__")
'''


def _ignored_roots() -> list:
    roots = {sys.prefix, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.__file__)}
    for p in sys.path:
        if p and ("site-packages" in p or "dist-packages" in p):
            roots.add(p)
    return [os.path.normcase(os.path.abspath(r)) for r in roots if r]


def run_traced(cmd: list, cwd, timeout: float = 600) -> tuple:
    log = Path(tempfile.mkdtemp(prefix="mise_")) / "events.jsonl"
    boot = log.parent / "boot.py"
    boot.write_text(BOOT, encoding="utf-8")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", str(boot), str(log), *cmd], cwd=str(cwd), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env,
                       stdin=subprocess.DEVNULL)
    events = []
    if log.is_file():
        events = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
    for p in log.parent.iterdir():
        p.unlink()
    log.parent.rmdir()
    return events, r.returncode, r.stderr


def _match(rel: str, globs) -> bool:
    return any(fnmatch.fnmatch(rel, g.replace("\\", "/")) or
               (g.endswith("/**") and rel.startswith(g[:-3].replace("\\", "/") + "/")) for g in globs)


def classify(events, cwd, reads=(), writes=(), script=None) -> dict:
    cwd_n = os.path.normcase(os.path.abspath(str(cwd)))
    ign = _ignored_roots()
    out = {"undeclared_read": set(), "undeclared_write": set(), "declared_read": set(), "declared_write": set(),
           "code": set(), "subprocess": [], "network": [], "listed": set()}
    script_n = os.path.normcase(os.path.abspath(os.path.join(str(cwd), script))) if script else None
    for e in events:
        k = e["kind"]
        if k in ("subprocess", "network"):
            out[k].append(e.get("what") or e.get("address"))
            continue
        p = os.path.normcase(e["path"])
        if "__pycache__" in p or p.endswith((".pyc", ".pth")) or any(p == r or p.startswith(r + os.sep) for r in ign):
            continue
        if p == script_n:
            continue
        inside = p == cwd_n or p.startswith(cwd_n + os.sep)
        shown = os.path.relpath(e["path"], str(cwd)).replace("\\", "/") if inside else e["path"]
        if k == "list":
            out["listed"].add(shown)
            continue
        if k == "read" and p.endswith((".py", ".pyi")):          # imports: code, listed apart (inside or out)
            out["code"].add(shown)
            continue
        if k == "read":
            out["declared_read" if (_match(shown, reads) or _match(shown, writes)) else "undeclared_read"].add(shown)
        else:
            out["declared_write" if _match(shown, writes) else "undeclared_write"].add(shown)
    return {k: sorted(v) if isinstance(v, set) else v for k, v in out.items()}


def format_report(c: dict) -> str:
    out = []
    for key, label in (("undeclared_read", "UNDECLARED READ"), ("undeclared_write", "UNDECLARED WRITE"),
                       ("subprocess", "SUBPROCESS"), ("network", "NETWORK"), ("declared_read", "ok read"),
                       ("declared_write", "ok write"), ("code", "code"), ("listed", "listed dir")):
        out += [f"{label:<17} {x}" for x in c[key]]
    bad = len(c["undeclared_read"]) + len(c["undeclared_write"]) + len(c["subprocess"]) + len(c["network"])
    out.append(f"{bad} undeclared ingredient(s); {len(c['declared_read'])} declared reads, "
               f"{len(c['declared_write'])} declared writes")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest
SCRIPT = '''import os, subprocess, sys
open("data/a.csv").read()
open("data/secret_b.csv").read()
os.makedirs("out", exist_ok=True)
with open("out/result.txt", "w") as f:
    f.write("1")
with open("log.txt", "a") as f:
    f.write("x")
os.listdir("data")
if "--spawn" in sys.argv:
    subprocess.run([sys.executable, "-c", "pass"])
'''


def _selftest() -> int:
    import shutil
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    tmp = Path(tempfile.mkdtemp(prefix="mise_st_"))
    try:
        (tmp / "data").mkdir()
        (tmp / "data" / "a.csv").write_text("1\n", encoding="utf-8")
        (tmp / "data" / "secret_b.csv").write_text("2\n", encoding="utf-8")
        (tmp / "job.py").write_text(SCRIPT, encoding="utf-8")
        ev, rc, err = run_traced(["job.py"], tmp)
        check("traced child ran cleanly", rc == 0)
        c = classify(ev, tmp, reads=["data/a.csv"], writes=["out/*"], script="job.py")
        check("hidden read of secret_b.csv reported", c["undeclared_read"] == ["data/secret_b.csv"])
        check("declared read and write are ok", c["declared_read"] == ["data/a.csv"]
              and c["declared_write"] == ["out/result.txt"])
        check("undeclared append and mkdir reported", "log.txt" in c["undeclared_write"]
              and "out" in c["undeclared_write"])
        check("stdlib and pycache reads ignored", not any("site-packages" in x or ".pyc" in x or "lib" + os.sep in x
                                                          for x in c["undeclared_read"]))
        check("directory listing recorded", "data" in c["listed"])
        c2 = classify(ev, tmp, reads=["data/*"], writes=["out", "out/*", "log.txt"], script="job.py")
        check("fully declared recipe has no undeclared ingredient",
              not c2["undeclared_read"] and not c2["undeclared_write"])
        ev3, _, _ = run_traced(["job.py", "--spawn"], tmp)
        check("subprocess reported", len(classify(ev3, tmp, ["data/*"], ["out", "out/*", "log.txt"],
                                                  "job.py")["subprocess"]) >= 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    if "--" not in argv:
        print("error: put the script (or -m module) after --", file=sys.stderr)
        return 2
    i = argv.index("--")
    opts, cmd = argv[:i], argv[i + 1:]
    reads, writes, cwd = [], [], "."
    j = 0
    while j < len(opts):
        if opts[j] in ("--reads", "--writes", "--cwd") and j + 1 < len(opts):
            {"--reads": reads.append, "--writes": writes.append}.get(opts[j], lambda v: None)(opts[j + 1])
            if opts[j] == "--cwd":
                cwd = opts[j + 1]
            j += 2
        else:
            print(f"error: unknown option {opts[j]}", file=sys.stderr)
            return 2
    if not cmd:
        print("error: nothing to run", file=sys.stderr)
        return 2
    ev, rc, err = run_traced(cmd, cwd)
    c = classify(ev, cwd, reads, writes, None if cmd[0] == "-m" else cmd[0])
    print(format_report(c))
    if rc != 0:
        print(f"(the script exited {rc}: {err.strip().splitlines()[-1] if err.strip() else ''})")
    bad = c["undeclared_read"] or c["undeclared_write"] or c["subprocess"] or c["network"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
