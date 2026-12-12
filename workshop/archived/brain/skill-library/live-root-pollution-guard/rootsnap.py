"""rootsnap.py - prove a test, fixture or scratch script did not touch the LIVE records.

    python rootsnap.py snap ROOT [--sub shared,data/forward] --out before.json
    python rootsnap.py diff before.json                       # re-scan the same root+subs; exit 1 on any change
    python rootsnap.py guard ROOT [--sub ...] -- CMD ARGS...   # snap, run CMD, diff; exit 1 if the live tree changed
    python rootsnap.py sandbox [--var AUTOTRADE_ROOT] [--live ROOT] [--sub ...] -- CMD ARGS...
                       # run CMD with VAR pointed at a fresh temp root; list what it wrote THERE; with --live, also
                       # prove the live tree did not change (exit 1 if it did)
    python rootsnap.py fixtures TESTS_DIR [...]               # module/session fixtures that run BEFORE the autouse
                                                             # fixture that points the root at a temp dir (tv-forge E17)
    python rootsnap.py --selftest

A file's fingerprint is (size, mtime_ns, sha256 of its last 4096 bytes): an append, a rewrite of the same size and a
touch all show. ADDED / REMOVED / CHANGED lines name each path. Read-only on ROOT.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TAIL = 4096


def _fp(p: Path) -> list:
    st = p.stat()
    with p.open("rb") as fh:
        if st.st_size > TAIL:
            fh.seek(-TAIL, os.SEEK_END)
        tail = fh.read(TAIL)
    return [st.st_size, st.st_mtime_ns, hashlib.sha256(tail).hexdigest()[:16]]


def snap(root: Path, subs: list[str]) -> dict:
    files = {}
    for s in subs:
        base = root / s
        if base.is_file():
            files[s.replace("\\", "/")] = _fp(base)
            continue
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file():
                try:
                    files[p.relative_to(root).as_posix()] = _fp(p)
                except OSError:
                    pass
    return {"root": str(root), "subs": subs, "files": files}


def diff(a: dict, b: dict) -> list[str]:
    fa, fb = a["files"], b["files"]
    out = [f"ADDED   {k}" for k in sorted(fb.keys() - fa.keys())]
    out += [f"REMOVED {k}" for k in sorted(fa.keys() - fb.keys())]
    for k in sorted(fa.keys() & fb.keys()):
        if fa[k] != fb[k]:
            what = "size %d->%d" % (fa[k][0], fb[k][0]) if fa[k][0] != fb[k][0] else \
                "same size, tail differs" if fa[k][2] != fb[k][2] else "touched (mtime only)"
            out.append(f"CHANGED {k} ({what})")
    return out


def _subs(argv: list[str]) -> list[str]:
    return argv[argv.index("--sub") + 1].split(",") if "--sub" in argv else ["shared"]


def _cmd(argv: list[str]) -> list[str]:
    if "--" not in argv:
        raise SystemExit("put the command after --")
    return argv[argv.index("--") + 1:]


def guard(root: Path, subs: list[str], cmd: list[str], env: dict | None = None) -> tuple[int, list[str]]:
    before = snap(root, subs)
    rc = subprocess.run(cmd, env=env).returncode
    return rc, diff(before, snap(root, subs))


def sandbox(cmd: list[str], var: str, live: Path | None, subs: list[str]) -> tuple[int, list[str], list[str]]:
    with tempfile.TemporaryDirectory(prefix="rootsnap_", ignore_cleanup_errors=True) as td:
        env = dict(os.environ)
        env[var] = td
        if live is not None:
            rc, changes = guard(live, subs, cmd, env)
        else:
            rc, changes = subprocess.run(cmd, env=env).returncode, []
        wrote = sorted(p.relative_to(td).as_posix() for p in Path(td).rglob("*") if p.is_file())
    return rc, changes, wrote


# --------------------------------------------------------------------------------------- fixture scope order
ROOT_WORDS = ("AUTOTRADE_ROOT", "temp_root", "isolate(", "tmp_root", "live_root")


def _fixture_info(fn: ast.AST) -> tuple[bool, str | None, bool] | None:
    """(is a fixture, its scope, autouse) or None when fn is not a pytest fixture."""
    for d in fn.decorator_list:
        t = ast.unparse(d)
        if "fixture" not in t:
            continue
        scope = None
        autouse = False
        if isinstance(d, ast.Call):
            for k in d.keywords:
                if k.arg == "scope" and isinstance(k.value, ast.Constant):
                    scope = k.value.value
                if k.arg == "autouse" and isinstance(k.value, ast.Constant):
                    autouse = bool(k.value.value)
        return True, scope, autouse
    return None


def fixtures(paths: list[Path]) -> list[str]:
    files = []
    for p in paths:
        files += sorted(p.rglob("*.py")) if p.is_dir() else [p]
    parsed = {}
    for f in files:
        try:
            parsed[f] = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            pass
    # autouse fixtures that point the root somewhere safe, per directory (conftest) or per file
    guards: dict[Path, list[tuple[str, str | None]]] = {}
    for f, tree in parsed.items():
        for fn in ast.walk(tree):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                info = _fixture_info(fn)
                if info and info[2] and any(w in ast.unparse(fn) for w in ROOT_WORDS):
                    key = f.parent if f.name == "conftest.py" else f
                    guards.setdefault(key, []).append((fn.name, info[1]))
    out = []
    order = {None: 0, "function": 0, "class": 1, "module": 2, "package": 3, "session": 4}
    for f, tree in parsed.items():
        mine = list(guards.get(f, []))
        for d in [f.parent, *f.parent.parents]:
            mine += guards.get(d, [])
        if not mine:
            continue
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            info = _fixture_info(fn)
            if not info or (fn.name, info[1]) in mine:
                continue
            args = {a.arg for a in fn.args.args}
            body = ast.unparse(fn)
            if any(w in body for w in ROOT_WORDS):
                continue                                    # it points the root somewhere itself
            tier = "R-SCOPE-ORDER?" if "tmp_path_factory" in body else "R-SCOPE-ORDER "
            for gname, gscope in mine:
                if order.get(info[1], 0) > order.get(gscope, 0) and gname not in args:
                    note = " (it writes to tmp_path_factory paths: check that nothing it calls resolves root())" \
                        if tier.endswith("?") else ""
                    out.append(f"{tier} {f}:{fn.lineno} fixture {fn.name} (scope={info[1]}) runs BEFORE the "
                               f"autouse root fixture {gname} (scope={gscope or 'function'}): anything it writes "
                               f"through root() goes to the LIVE root{note}")
                    break
    return out


# ----------------------------------------------------------------------------------------------------- selftest
def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    py = sys.executable
    with tempfile.TemporaryDirectory() as td:
        live = Path(td) / "live"
        (live / "shared").mkdir(parents=True)
        chain = live / "shared" / "tries.chain.jsonl"
        chain.write_text('{"seq": 1}\n', encoding="utf-8")
        (live / "data").mkdir()
        polluter = Path(td) / "polluter.py"
        polluter.write_text("import os, pathlib\nr = pathlib.Path(os.environ.get('AUTOTRADE_ROOT') or r'%s')\n"
                            "(r / 'shared').mkdir(parents=True, exist_ok=True)\n"
                            "with open(r / 'shared' / 'tries.chain.jsonl', 'a', encoding='utf-8') as f:\n"
                            "    f.write('{\"seq\": 2, \"fixture\": true}\\n')\n" % live, encoding="utf-8")
        clean = Path(td) / "clean.py"
        clean.write_text("print('reads only')\n", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "AUTOTRADE_ROOT"}
        rc, ch = guard(live, ["shared", "data"], [py, "-I", str(polluter)], env)
        check("guard: a script appending to the live chain is caught (CHANGED)", any(c.startswith("CHANGED shared/tries")
                                                                                       for c in ch))
        rc, ch = guard(live, ["shared", "data"], [py, "-I", str(clean)], env)
        check("guard: a read-only script leaves no change", ch == [] and rc == 0)
        rc, ch, wrote = sandbox([py, "-I", str(polluter)], "AUTOTRADE_ROOT", live, ["shared"])
        check("sandbox: the same polluter, pointed at a temp root, leaves the live tree unchanged", ch == [])
        check("sandbox: and the tool lists what it wrote in the temp root", wrote == ["shared/tries.chain.jsonl"])
        a = snap(live, ["shared"])
        (live / "shared" / "new.chain.jsonl").write_text("x", encoding="utf-8")
        size = chain.stat().st_size
        chain.write_bytes(b"Z" * (size - 1) + b"\n")
        os.utime(chain, ns=(a["files"]["shared/tries.chain.jsonl"][1],) * 2)
        d = diff(a, snap(live, ["shared"]))
        check("diff: a new file is ADDED", "ADDED   shared/new.chain.jsonl" in d)
        check("diff: a same-size rewrite with the old mtime is still CHANGED (tail hash)",
              any("same size, tail differs" in x for x in d))
        out = Path(td) / "snap.json"
        out.write_text(json.dumps(a), encoding="utf-8")
        check("diff command exits 1 on a changed tree", main(["diff", str(out)]) == 1)
        tests = Path(td) / "tests"
        tests.mkdir()
        (tests / "conftest.py").write_text(
            "import pytest\n@pytest.fixture(autouse=True)\ndef _root(tmp_path, monkeypatch):\n"
            "    monkeypatch.setenv('AUTOTRADE_ROOT', str(tmp_path))\n", encoding="utf-8")
        (tests / "test_bad.py").write_text(
            "import pytest\n@pytest.fixture(scope='module')\ndef views():\n    return register_views()\n",
            encoding="utf-8")
        (tests / "test_good.py").write_text(
            "import pytest\n@pytest.fixture\ndef views():\n    return register_views()\n"
            "@pytest.fixture(scope='module')\ndef table():\n    return [1, 2]\n", encoding="utf-8")
        found = fixtures([tests])
        check("fixtures: a module-scoped fixture under a function-scoped autouse root fixture is flagged",
              any("test_bad.py" in f and "R-SCOPE-ORDER" in f for f in found))
        check("fixtures: function-scoped fixtures are not flagged",
              not any("test_good.py" in f and "views" in f for f in found))
        (tests / "conftest.py").write_text(
            "import pytest\n@pytest.fixture(autouse=True, scope='session')\ndef _root(tmp_path_factory):\n"
            "    import os; os.environ['AUTOTRADE_ROOT'] = str(tmp_path_factory.mktemp('r'))\n", encoding="utf-8")
        check("fixtures: a session-scoped autouse root fixture covers module fixtures (0 findings)", fixtures([tests]) == [])
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == "--selftest":
        return 0 if _selftest() else 1
    if cmd == "snap":
        s = snap(Path(argv[1]), _subs(argv))
        Path(argv[argv.index("--out") + 1]).write_text(json.dumps(s), encoding="utf-8")
        print(f"snapped {len(s['files'])} files under {argv[1]} {s['subs']}")
        return 0
    if cmd == "diff":
        a = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        d = diff(a, snap(Path(a["root"]), a["subs"]))
        print("\n".join(d) if d else "UNCHANGED")
        return 1 if d else 0
    if cmd == "guard":
        rc, d = guard(Path(argv[1]), _subs(argv[:argv.index("--")] if "--" in argv else argv), _cmd(argv))
        print("\n".join(d) if d else "LIVE TREE UNCHANGED")
        print(f"VERDICT: {'POLLUTED' if d else 'CLEAN'} (command exit {rc})")
        return 1 if d else rc
    if cmd == "sandbox":
        head = argv[:argv.index("--")] if "--" in argv else argv
        var = head[head.index("--var") + 1] if "--var" in head else "AUTOTRADE_ROOT"
        live = Path(head[head.index("--live") + 1]) if "--live" in head else None
        rc, d, wrote = sandbox(_cmd(argv), var, live, _subs(head))
        print(f"wrote {len(wrote)} file(s) in the temp root: " + ", ".join(wrote[:20]))
        if live is not None:
            print("\n".join(d) if d else "LIVE TREE UNCHANGED")
        print(f"VERDICT: {'POLLUTED' if d else 'CLEAN'} (command exit {rc})")
        return 1 if d else rc
    if cmd == "fixtures":
        found = fixtures([Path(a) for a in argv[1:]])
        print("\n".join(found) if found else "no fixture runs before its root guard")
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
