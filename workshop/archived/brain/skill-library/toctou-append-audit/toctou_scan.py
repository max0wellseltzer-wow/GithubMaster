"""toctou_scan.py - find check-then-append races, lock files a crash leaves behind, and process kills by pattern.

    python toctou_scan.py scan PATH [PATH ...] [--json]
    python toctou_scan.py template --append pkg.mod:append_fn --read pkg.mod:read_fn [--procs 8 --each 25] > test_x.py
    python toctou_scan.py --selftest

Rules (each one is a scar):
  T-READ-APPEND  a function reads a chain/registry/file (read_text, json.load, open 'r', read_*/load_*/last_*/
                 entries/exists...) and LATER appends (open 'a', <chain|ledger|log|registry|store>.append*(),
                 append_*()) with no `with ...lock...` around both and not via append_if. Two processes can both
                 read "no SIGNAL for this bar yet" and both append one (tv-forge E42, E43; tv-ledger E3).
  T-LOCK-LEAK    a lock FILE is created (open 'x', O_EXCL, touch(exist_ok=False), write to a *lock* path) and its
                 release (unlink/remove) is not in a `finally:` - a crash leaves it held forever (tv-screener E53).
                 Also T-LOCK-STALE when nothing in the function reads a pid or mtime to break a dead holder's lock.
  T-PKILL        `pkill -f` / `pgrep -f` / `killall` / `taskkill /IM python*` in code or scripts: a pattern also
                 matches the shell that runs it (tv-forge E64). Kill by recorded pid instead.
The template is an N-process append test: N processes x K appends, then exactly N*K records, unique contiguous
seq. Runs under pytest or as a plain script. Findings are places to look; read each one.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

READ_CALLS = re.compile(r"^(read_text|read_bytes|read|readlines|load|loads|exists|is_file|isfile|"
                        r"(read|load|last|tail|entries|head|latest|seen|has|already|find)\w*)$")
STORE = re.compile(r"chain|ledger|registry|journal|^ch$|_log$|^log$", re.I)    # not lists named entries/records
PKILL = re.compile(r"\bpkill\s+-f\b|\bpgrep\s+-f\b|\bkillall\b|taskkill\s+/IM\s+python", re.I)
CODE_EXT = {".py", ".sh", ".bat", ".cmd", ".ps1"}


def _name(call: ast.Call) -> str:
    f = call.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def _mode(call: ast.Call) -> str | None:
    """The mode string of open(path, mode) / path.open(mode), or None when not an open call."""
    if _name(call) != "open":
        return None
    args = call.args[1:] if isinstance(call.func, ast.Name) else call.args[:1]
    for a in list(args) + [k.value for k in call.keywords if k.arg == "mode"]:
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            return a.value
    return "r"


ATOMIC = {"append_if", "append_unless", "append_once"}
STATE_READS = re.compile(r"^(entries|entries_of|last\w*|latest\w*|seen|tail\w*|head|already\w*|find_\w+|has_\w+)$")


def _is_append(call: ast.Call) -> bool:
    m = _mode(call)
    if m is not None:
        return "a" in m
    n = _name(call)
    if n in ATOMIC:
        return False
    if (n.startswith("append_") or n.endswith("_append")) and isinstance(call.func, ast.Attribute):
        return bool(STORE.search(ast.unparse(call.func.value)))
    if n.startswith("append_") or n.endswith("_append"):
        return True
    if n in ("append", "append_record", "seal", "add_record") and isinstance(call.func, ast.Attribute):
        return bool(STORE.search(ast.unparse(call.func.value)))
    return False


def _is_read(call: ast.Call) -> bool:
    m = _mode(call)
    if m is not None:
        return "r" in m and "+" not in m or m == "r"
    return bool(READ_CALLS.match(_name(call))) and _name(call) not in ATOMIC


def _target(call: ast.Call) -> set[str]:
    """Identifiers naming what a call reads or writes: its receiver (path.open, chain.append) or open()'s path."""
    node = call.func.value if isinstance(call.func, ast.Attribute) else (call.args[0] if call.args else None)
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | \
        {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} if node is not None else set()


def _related(read: ast.Call, app: ast.Call) -> bool:
    """A state read (entries/last/seen...) anywhere, or any read of the same thing the append writes."""
    return bool(STATE_READS.match(_name(read))) or bool(_target(read) & _target(app) - {"self", "base", "Path"})


def _locked_lines(fn: ast.AST) -> list[tuple[int, int]]:
    spans = []
    for n in ast.walk(fn):
        if isinstance(n, (ast.With, ast.AsyncWith)) and any("lock" in ast.unparse(i.context_expr).lower() or
                                                            "pen" in ast.unparse(i.context_expr).lower()
                                                            for i in n.items):
            spans.append((n.lineno, n.end_lineno or n.lineno))
    return spans


def _funcs(tree):
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def scan_py(path: Path, src: str) -> list[tuple[str, str, int, str]]:
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    out = []
    p = str(path)
    for fn in _funcs(tree):
        if "lock" in fn.name.lower():
            continue
        calls = sorted((c for c in ast.walk(fn) if isinstance(c, ast.Call)), key=lambda c: c.lineno)
        reads = [c for c in calls if _is_read(c)]
        apps = [c for c in calls if _is_append(c)]
        spans = _locked_lines(fn)
        for a in apps:
            prior = [r for r in reads if (r.lineno < a.lineno or (r.lineno == a.lineno and r is not a))
                     and _related(r, a)]
            if not prior:
                continue
            r = prior[0]
            if any(s <= r.lineno and a.lineno <= e for s, e in spans):
                continue
            out.append(("T-READ-APPEND", p, a.lineno, f"{fn.name}() reads ({ast.unparse(r.func)[:30]}, line "
                                                      f"{r.lineno}) then appends ({ast.unparse(a.func)[:30]}) with no "
                                                      "lock around both: two processes can both append"))
            break
        # lock files
        creates = []
        for c in calls:
            text = ast.unparse(c)
            m = _mode(c)
            if (m is not None and "x" in m) or "O_EXCL" in text or \
                    (_name(c) == "touch" and any(k.arg == "exist_ok" and isinstance(k.value, ast.Constant)
                                                 and k.value.value is False for k in c.keywords)) or \
                    (_name(c) in ("write_text", "write_bytes") and "lock" in ast.unparse(c.func).lower()):
                if "lock" in text.lower():                  # 'x' mode alone is often "never overwrite", not a lock
                    creates.append(c)
        if creates:
            finals = [s for t in ast.walk(fn) if isinstance(t, ast.Try) for s in t.finalbody]
            final_text = " ".join(ast.unparse(s) for s in finals)
            body = ast.unparse(fn)
            hands_back = any(isinstance(r, ast.Return) and r.value is not None and "lock" in ast.unparse(r.value).lower()
                             for r in ast.walk(fn))         # an acquire() that returns the lock: the caller releases
            if not hands_back and not re.search(r"unlink|remove|rmdir|release", final_text):
                out.append(("T-LOCK-LEAK", p, creates[0].lineno, f"{fn.name}() creates a lock file but does not "
                                                                  "release it in a finally: a crash leaves it held"))
            if not re.search(r"pid|st_mtime|getmtime|stale|alive|age", body):
                out.append(("T-LOCK-STALE", p, creates[0].lineno, f"{fn.name}() has no way to break a dead "
                                                                   "holder's lock (no pid / mtime / age check)"))
    return out


def scan(paths: list[Path]) -> list[tuple[str, str, int, str]]:
    out = []
    for root in paths:
        for f in sorted(root.rglob("*")) if root.is_dir() else [root]:
            if not f.is_file() or f.suffix.lower() not in CODE_EXT or ".git" in f.parts:
                continue
            src = f.read_text(encoding="utf-8", errors="replace")
            if f.suffix == ".py":
                out += scan_py(f, src)
            for i, line in enumerate(src.splitlines(), 1):
                if PKILL.search(line) and not line.lstrip().startswith(("#", "rem ", "REM ", "::")):
                    out.append(("T-PKILL", str(f), i, f"kill by pattern ({PKILL.search(line).group(0)}): it can match "
                                                      "its own shell or a peer - kill a recorded pid"))
    return out


TEMPLATE = '''"""N-process append test (generated by toctou_scan.py template). Runs under pytest or as a plain script.
{procs} processes x {each} appends through {append}; afterwards there must be exactly {total} records with unique,
contiguous seq numbers. A check-then-append without a lock fails this (duplicate or missing seq), usually within a
few runs; run it 3 times before calling it green."""
import importlib
import multiprocessing as mp
import sys
import tempfile
from pathlib import Path

APPEND, READ, PROCS, EACH = "{append}", "{read}", {procs}, {each}


def _load(spec):
    mod, fn = spec.split(":")
    return getattr(importlib.import_module(mod), fn)


def _worker(path, who):
    append = _load(APPEND)
    for i in range(EACH):
        append(Path(path), {{"who": who, "i": i}})


def test_parallel_appends_keep_the_chain_whole(tmp_path=None):
    tmp = Path(tmp_path or tempfile.mkdtemp())
    path = tmp / "race.chain.jsonl"
    ctx = mp.get_context("spawn")
    procs = [ctx.Process(target=_worker, args=(str(path), w)) for w in range(PROCS)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(120)
    assert all(p.exitcode == 0 for p in procs), [p.exitcode for p in procs]
    recs = _load(READ)(path)
    seqs = [r["seq"] for r in recs]
    assert len(recs) == PROCS * EACH, f"{{len(recs)}} records, expected {{PROCS * EACH}}"
    assert sorted(seqs) == list(range(min(seqs), min(seqs) + len(seqs))), "seq numbers are not unique and contiguous"


if __name__ == "__main__":
    test_parallel_appends_keep_the_chain_whole()
    print("PARALLEL APPEND OK")
'''


def template(append: str, read: str, procs: int, each: int) -> str:
    return TEMPLATE.format(append=append, read=read, procs=procs, each=each, total=procs * each)


# ----------------------------------------------------------------------------------------------------- selftest
TOY = '''import json, os, time
from pathlib import Path


def read(path):
    p = Path(path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x] if p.exists() else []


def append_locked(path, rec):
    lock = str(path) + ".lock"
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):   # Windows: a just-unlinked lock is "delete pending" (tv-core E13)
            time.sleep(0.001)
    try:
        seq = len(read(path))
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(rec, seq=seq)) + "\\n")
    finally:
        os.close(fd)
        os.unlink(lock)
'''
PLANT = {
    "chain.py": "def seal_signal(chain, bar):\n    if any(r['bar'] == bar for r in chain.entries()):\n        return None\n"
                "    return chain.append({'kind': 'SIGNAL', 'bar': bar})\n",
    "nightly.py": "import os\ndef run(lock):\n    fd = os.open(lock, os.O_CREAT | os.O_EXCL)\n    work()\n    os.unlink(lock)\n",
    "stop.sh": "pkill -f 'forge serve'\n",
}
CLEAN = {
    "chain.py": "def seal_signal(chain, bar, writer_lock):\n    with writer_lock():\n"
                "        if any(r['bar'] == bar for r in chain.entries()):\n            return None\n"
                "        return chain.append({'kind': 'SIGNAL', 'bar': bar})\n"
                "def seal_once(chain, bar):\n    n = len(chain.entries())\n    return chain.append_if(lambda rs: bar not in rs, {'bar': bar})\n",
    "nightly.py": "import os\ndef run(lock):\n    if os.path.exists(lock) and stale(os.path.getmtime(lock)):\n"
                  "        os.unlink(lock)\n    fd = os.open(lock, os.O_CREAT | os.O_EXCL)\n    try:\n        work()\n"
                  "    finally:\n        os.close(fd)\n        os.unlink(lock)\n",
    "stop.sh": "kill \"$(cat serve.pid)\"\n",
}


def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        for kind, files in (("plant", PLANT), ("clean", CLEAN)):
            (base / kind).mkdir()
            for n, s in files.items():
                (base / kind / n).write_text(s, encoding="utf-8")
        fp = scan([base / "plant"])
        rules = {r for r, *_ in fp}
        check("T-READ-APPEND: entries() then chain.append() without a lock (tv-forge E42)", "T-READ-APPEND" in rules)
        check("T-LOCK-LEAK: O_EXCL lock released outside finally (tv-screener E53)", "T-LOCK-LEAK" in rules)
        check("T-LOCK-STALE: no pid/mtime check to break a dead holder", "T-LOCK-STALE" in rules)
        check("T-PKILL: pkill -f in a script (tv-forge E64)", "T-PKILL" in rules)
        fc = scan([base / "clean"])
        check("clean twins (with-lock, append_if, finally + stale check, kill by pid): 0 findings", fc == [])
        if fc:
            print("   ", fc)
        check("a list.append after a read is NOT an append to a store",
              scan_py(Path("x.py"), "def f(ch):\n    rows = ch.entries()\n    out = []\n    out.append(rows)\n") == [])
        (base / "toy.py").write_text(TOY, encoding="utf-8")
        t = base / "test_parallel.py"
        t.write_text(template("toy:append_locked", "toy:read", 4, 10), encoding="utf-8")
        p = subprocess.run([sys.executable, str(t)], cwd=base, capture_output=True, text=True, timeout=300,
                           env={**__import__("os").environ, "PYTHONPATH": str(base)})
        check("template: renders, and runs green on a locked append (4 procs x 10)",
              p.returncode == 0 and "PARALLEL APPEND OK" in p.stdout)
        if p.returncode:
            print("   ", p.stderr[-400:])
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "template":
        get = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
        if not get("--append") or not get("--read"):
            print("template needs --append pkg.mod:fn --read pkg.mod:fn")
            return 2
        print(template(get("--append"), get("--read"), int(get("--procs", 8)), int(get("--each", 25))))
        return 0
    if argv[0] == "scan":
        found = scan([Path(a) for a in argv[1:] if not a.startswith("--")])
        if "--json" in argv:
            print(json.dumps([dict(zip(("rule", "path", "line", "why"), f)) for f in found], indent=1))
        else:
            for r, p, ln, why in found:
                print(f"{r:14} {p}:{ln}  {why}")
            print(f"{len(found)} finding(s)")
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
