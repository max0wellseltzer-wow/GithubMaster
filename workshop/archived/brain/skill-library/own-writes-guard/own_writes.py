"""own-writes-guard: a test-isolation guard that records only THIS process's writes, at the one write chokepoint,
instead of diffing shared files before and after (which blames the test run for every other writer: a scheduled
task, a peer session, a nightly job).

    python own_writes.py snippet [--module tv_core.chain] [--cls Chain] [--method _write_many] [--path-attr path]
                                 [--root-env AUTOTRADE_ROOT] [--parents 2] [--subdir shared] [--glob "*.chain.jsonl"]
        prints a conftest.py session fixture: wrap CLS.METHOD, note every call whose self.PATH-ATTR lies in the
        shared folder (a test wrote there: fail), and still fail if any shared file was REWRITTEN rather than
        appended to (whoever did it).
    python own_writes.py audit ROOT          # classify every conftest.py guard fixture under ROOT
    python own_writes.py --selftest

Audit verdicts per fixture: OWN_WRITES (chokepoint wrapper; good), SNAPSHOT_DIFF (before == after on shared bytes:
flags foreign appends; replace it), APPEND_ONLY (prefix check only: tolerates foreign appends but cannot see the
test's own appends; add a chokepoint), REDIRECT_ONLY (a conftest that only points a *ROOT* variable at tmp per
test, with no session guard: a module- or session-scoped fixture that writes before the redirect goes unseen).
"""
from __future__ import annotations

import ast
import os
import sys
import tempfile
import types
from pathlib import Path

SKIP = {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache", ".ruff_cache", ".pytest_cache",
        "ideas", "rescued", "SESSION_DUMPS", "Claude outputs", ".claude", "data", "site-packages"}

TEMPLATE = '''

@pytest.fixture(autouse=True, scope="session")
def _shared_files_untouched_by_tests():
    """No test writes the REAL shared files. This process's own writes are recorded where every write passes
    ({module}.{cls}.{method}); other processes (scheduled tasks, peer sessions) may append meanwhile, which a
    before/after byte diff would wrongly blame on the tests. A rewrite (not a pure append) fails whoever made it."""
    import os
    from pathlib import Path

    import {module} as _owg_mod
    root = Path(os.environ.get("{root_env}") or Path(__file__).resolve().parents[{parents}])
    shared = (root / "{subdir}").resolve()
    files = sorted(shared.glob("{glob}")) if shared.exists() else []
    before = {{p: p.read_bytes() for p in files}}
    ours: list[str] = []
    real = _owg_mod.{cls}.{method}

    def recording(self, *args, **kwargs):
        if Path(self.{path_attr}).resolve().parent == shared:
            ours.append(str(self.{path_attr}))
        return real(self, *args, **kwargs)

    _owg_mod.{cls}.{method} = recording
    try:
        yield
    finally:
        _owg_mod.{cls}.{method} = real
    assert not ours, f"a test wrote to the real shared files: {{sorted(set(ours))}}"
    rewritten = [str(p) for p in files if not (p.exists() and p.read_bytes().startswith(before[p]))]
    assert not rewritten, f"the real shared files were rewritten, not appended to: {{rewritten}}"
'''


def snippet(module="tv_core.chain", cls="Chain", method="_write_many", path_attr="path", root_env="AUTOTRADE_ROOT",
            parents=2, subdir="shared", glob="*.chain.jsonl") -> str:
    return "import pytest\n" + TEMPLATE.format(module=module, cls=cls, method=method, path_attr=path_attr,
                                               root_env=root_env, parents=parents, subdir=subdir, glob=glob)


# ---------- audit ----------
SNAP_HINTS = ("read_bytes(", "sha256(", "getmtime(", ".stat()", "read_text(")


def classify(fn: ast.FunctionDef) -> str | None:
    src = ast.unparse(fn)
    snap_names = set()
    for n in ast.walk(fn):
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None and any(h in ast.unparse(n.value) for h in SNAP_HINTS):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                snap_names |= {x.id for x in ast.walk(t) if isinstance(x, ast.Name)}
    choke = any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Attribute) for t in n.targets)
                and any(isinstance(d, ast.FunctionDef) for d in fn.body) for n in ast.walk(fn)) or \
        ("monkeypatch.setattr" in src and any(isinstance(d, ast.FunctionDef) for d in fn.body) and "append(" in src)
    eq = False
    for n in ast.walk(fn):
        if isinstance(n, ast.Compare) and any(isinstance(o, (ast.Eq, ast.NotEq)) for o in n.ops):
            names = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
            if names & snap_names and any(h in ast.unparse(n) for h in SNAP_HINTS + ("before", "after")):
                eq = True
    prefix = "startswith(" in src and bool(snap_names)
    if choke and (snap_names or "append(" in src):
        return "OWN_WRITES"
    if snap_names and eq:
        return "SNAPSHOT_DIFF"
    if snap_names and prefix:
        return "APPEND_ONLY"
    return None


def _is_fixture(fn: ast.FunctionDef) -> bool:
    return any("fixture" in ast.unparse(d) for d in fn.decorator_list)


def conftests(root: Path):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        if "conftest.py" in files:
            yield Path(dirpath) / "conftest.py"


def audit(root: Path) -> list[tuple[str, str, int, str]]:
    rows = []
    for f in conftests(root):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        found = 0
        for fn in ast.walk(tree):
            if isinstance(fn, ast.FunctionDef) and _is_fixture(fn):
                v = classify(fn)
                if v:
                    found += 1
                    rows.append((v, f.relative_to(root).as_posix(), fn.lineno, fn.name))
        if not found:
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and ast.unparse(n.func).endswith("setenv") and n.args and \
                        "ROOT" in ast.unparse(n.args[0]).upper():
                    rows.append(("REDIRECT_ONLY", f.relative_to(root).as_posix(), n.lineno, ast.unparse(n.args[0])))
                    break
    return sorted(rows, key=lambda r: (r[0] != "SNAPSHOT_DIFF", r[0], r[1]))


# ---------- selftest ----------
FAKE_CHAIN = '''from pathlib import Path


class Log:
    def __init__(self, path):
        self.path = Path(path)

    def _write_many(self, kind, bodies):
        with open(self.path, "ab") as fh:
            for b in bodies:
                fh.write((kind + ":" + b + "\\n").encode())
'''


def _drive(gen_fn, during) -> str:
    """Run a generator fixture the way pytest does: setup, the test body, teardown. Returns OK or the error."""
    g = gen_fn()
    next(g)
    try:
        during()
    finally:
        try:
            next(g)
        except StopIteration:
            return "OK"
        except AssertionError as e:
            return f"FAIL: {e}"
    return "OK"


def _selftest() -> int:
    ok: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="owg_selftest_") as t:
        t = Path(t)
        (t / "pkg").mkdir()
        (t / "pkg" / "fakelog.py").write_text(FAKE_CHAIN, encoding="utf-8")
        shared = t / "root" / "shared"
        shared.mkdir(parents=True)
        reg = shared / "registry.log.jsonl"
        reg.write_bytes(b"old:1\n")
        sys.path.insert(0, str(t / "pkg"))
        stub = types.ModuleType("pytest")
        stub.fixture = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
        saved = sys.modules.get("pytest")
        sys.modules["pytest"] = stub
        os.environ["OWG_SELFTEST_ROOT"] = str(t / "root")
        try:
            code = snippet(module="fakelog", cls="Log", method="_write_many", root_env="OWG_SELFTEST_ROOT",
                           glob="*.log.jsonl")
            ns: dict = {"__file__": str(t / "x" / "tests" / "conftest.py")}
            exec(compile(code, "conftest_snippet", "exec"), ns)
            guard = ns["_shared_files_untouched_by_tests"]
            import fakelog
            r = _drive(guard, lambda: fakelog.Log(reg)._write_many("run", ["synthetic"]))
            ok["known-bad: the test process writes the shared file -> FAIL (ours)"] = "a test wrote" in r
            reg.write_bytes(b"old:1\n")
            r = _drive(guard, lambda: reg.open("ab").write(b"hourly-task:tick\n"))
            ok["known-good: another process appends (hourly task) -> OK"] = r == "OK"
            r = _drive(guard, lambda: reg.write_bytes(b"rewritten\n"))
            ok["known-bad: someone rewrites the shared file -> FAIL (rewritten)"] = "rewritten" in r
            reg.write_bytes(b"old:1\n")
            r = _drive(guard, lambda: fakelog.Log(t / "elsewhere.log.jsonl")._write_many("run", ["x"]))
            ok["a write outside the shared folder (tmp root) -> OK"] = r == "OK"
            ok["the chokepoint is restored after teardown"] = fakelog.Log._write_many.__name__ == "_write_many"

            def naive():
                before = reg.read_bytes()
                yield
                assert reg.read_bytes() == before, "shared file changed"
            r = _drive(naive, lambda: reg.open("ab").write(b"hourly-task:tick\n"))
            ok["the old snapshot-diff guard wrongly fails on the foreign append (the bug reproduced)"] = r.startswith("FAIL")
            proj = t / "ws" / "a" / "tests"
            proj.mkdir(parents=True)
            (proj / "conftest.py").write_text(snippet(), encoding="utf-8")
            p2 = t / "ws" / "b" / "tests"
            p2.mkdir(parents=True)
            (p2 / "conftest.py").write_text(
                "import pytest\n\n@pytest.fixture(autouse=True, scope='session')\ndef g():\n"
                "    before = {p: p.read_bytes() for p in FILES}\n    yield\n"
                "    after = {p: p.read_bytes() for p in FILES}\n    assert after == before\n", encoding="utf-8")
            p3 = t / "ws" / "c" / "tests"
            p3.mkdir(parents=True)
            (p3 / "conftest.py").write_text(
                "import pytest\n\n@pytest.fixture(autouse=True)\ndef g():\n"
                "    before = {p: p.read_bytes() for p in FILES}\n    yield\n"
                "    assert all(p.read_bytes().startswith(before[p]) for p in FILES)\n\n"
                "@pytest.fixture\ndef unrelated(tmp_path):\n    return tmp_path\n", encoding="utf-8")
            got = {r[1].split("/")[0]: r[0] for r in audit(t / "ws")}
            ok["audit: generated snippet is OWN_WRITES"] = got.get("a") == "OWN_WRITES"
            ok["audit: before == after guard is SNAPSHOT_DIFF"] = got.get("b") == "SNAPSHOT_DIFF"
            ok["audit: prefix-only guard is APPEND_ONLY, unrelated fixture not listed"] = (
                got.get("c") == "APPEND_ONLY" and len(audit(t / "ws")) == 3)
            p4 = t / "ws" / "d" / "tests"
            p4.mkdir(parents=True)
            (p4 / "conftest.py").write_text(
                "import pytest\n\n@pytest.fixture(autouse=True)\ndef iso(tmp_path, monkeypatch):\n"
                "    monkeypatch.setenv('AUTOTRADE_ROOT', str(tmp_path))\n", encoding="utf-8")
            got = {r[1].split("/")[0]: r[0] for r in audit(t / "ws")}
            ok["audit: a per-test root redirect with no session guard is REDIRECT_ONLY"] = got.get("d") == "REDIRECT_ONLY"
        finally:
            sys.path.remove(str(t / "pkg"))
            sys.modules.pop("fakelog", None)
            if saved is not None:
                sys.modules["pytest"] = saved
            else:
                sys.modules.pop("pytest", None)
            os.environ.pop("OWG_SELFTEST_ROOT", None)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"[own-writes-guard] selftest {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    if argv[:1] == ["audit"] and len(argv) == 2:
        rows = audit(Path(argv[1]))
        for v, f, line, name in rows:
            print(f"{v:14} {f}:{line}  {name}")
        c = {k: sum(r[0] == k for r in rows) for k in ("OWN_WRITES", "SNAPSHOT_DIFF", "APPEND_ONLY", "REDIRECT_ONLY")}
        print(f"[own-writes-guard] {len(rows)} conftest rows: " +", ".join(f"{k} {v}" for k, v in c.items()))
        return 1 if c["SNAPSHOT_DIFF"] else 0
    if argv[:1] == ["snippet"]:
        keys = {"--module": "module", "--cls": "cls", "--method": "method", "--path-attr": "path_attr",
                "--root-env": "root_env", "--parents": "parents", "--subdir": "subdir", "--glob": "glob"}
        kw = {keys[a]: argv[i + 1] for i, a in enumerate(argv) if a in keys and i + 1 < len(argv)}
        print(snippet(**kw))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
