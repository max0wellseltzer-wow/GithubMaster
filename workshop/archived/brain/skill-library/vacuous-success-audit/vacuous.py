"""vacuous.py - catch success that is claimed on nothing (exit 0 / OK / done after doing no work).

Two halves:
  run   - run a command on hostile-empty inputs (an empty dir, a missing path, a dir holding one 0-byte file) and
          demand either a non-zero exit or an explicit honest word (NOTHING / EMPTY / UNDERPOWERED / NO DATA ...).
  scan  - AST rules over .py files for the shapes behind 13 vacuous-success errata:
            V-DICT-TRUTH   `if not f(...)` / `if f(...)` where f only ever returns a dict  (tv-forge E1)
            V-RC-UNREAD    a test runs subprocess.run without check=True and never reads .returncode (tv-screener E64)
            V-ERR-UNREAD   a test gets a result dict/obj and never reads is_error / error / ok  (tv-forge E27)
            V-NO-ASSERT    a test function with no assert, no pytest.raises, no self.assert*  (smoke that cannot fail)
            V-OK-UNSIZED   a function writes a file and reports OK/done/written without ever checking a size or
                           count (tv-screener E41: a 0-byte file and the chain said every step OK)

    python vacuous.py run --cmd "python -m mypkg analyse {path}" [--timeout 60]
    python vacuous.py scan PATH [PATH ...] [--json]
    python vacuous.py --selftest

Exit codes: run -> 0 all honest, 1 any VACUOUS; scan -> 0 no findings, 1 findings; 2 bad usage.
A finding is a place to look, not a verdict: read the line before calling it a bug.
"""
from __future__ import annotations

import ast
import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

HONEST = re.compile(r"\b(NOTHING|EMPTY|UNDERPOWERED|NO[ _-]?DATA|NO[ _-]?INPUT|NO[ _-]?ROWS|NOT[ _-]?FOUND|MISSING|"
                    r"SKIPPED|0 rows|0 files|0 items|zero rows|refus\w*|no such)\b", re.I)
CLAIM = re.compile(r"\b(OK|PASS(ED)?|done|success\w*|written|wrote|complete[d]?|all good|green)\b", re.I)


# ----------------------------------------------------------------------------------------------------- run half
def make_fixtures(base: Path) -> dict[str, Path]:
    empty = base / "empty_dir"
    empty.mkdir()
    zero = base / "zero_byte_dir"
    zero.mkdir()
    (zero / "data.csv").write_bytes(b"")
    return {"empty-dir": empty, "missing-path": base / "does_not_exist", "zero-byte-file": zero / "data.csv",
            "zero-byte-dir": zero}


def judge(rc: int, out: str) -> str:
    """HONEST when it failed loudly or named the emptiness; VACUOUS when it exited 0 without saying so."""
    if rc != 0:
        return "HONEST(exit %d)" % rc
    if HONEST.search(out):
        return "HONEST(said %s)" % HONEST.search(out).group(0)
    return "VACUOUS(exit 0%s)" % (", claimed '%s'" % CLAIM.search(out).group(0) if CLAIM.search(out) else ", silent")


def run_cmd(template: str, timeout: float) -> list[tuple[str, str, str]]:
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for name, path in make_fixtures(Path(td)).items():
            cmd = template.replace("{path}", str(path))
            try:
                args = cmd if sys.platform == "win32" else shlex.split(cmd)
                p = subprocess.run(args, capture_output=True, timeout=timeout, cwd=td,
                                   encoding="utf-8", errors="replace")
                verdict = judge(p.returncode, (p.stdout or "") + (p.stderr or ""))
                tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1:] or [""]
            except subprocess.TimeoutExpired:
                verdict, tail = "HONEST(timeout - but check it)", [""]
            rows.append((name, verdict, tail[0][:100]))
    return rows


# ---------------------------------------------------------------------------------------------------- scan half
def _is_test(path: Path) -> bool:
    return path.name.startswith("test_") or path.name.endswith("_test.py") or "tests" in path.parts


def _funcs(tree: ast.AST):
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _dict_only(fn: ast.AST) -> bool:
    rets = [r for r in ast.walk(fn) if isinstance(r, ast.Return)]
    if not rets:
        return False
    for r in rets:
        v = r.value
        if isinstance(v, ast.Dict) or (isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "dict"):
            continue
        return False
    return True


def _callee(n: ast.AST) -> str | None:
    if isinstance(n, ast.Call):
        f = n.func
        return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
    return None


def _call_key(n: ast.AST) -> tuple | None:
    """f() -> any top-level f; mod.f() -> f defined in mod.py; self.f()/cls.f() -> a method f. Anything else: unknown."""
    if not isinstance(n, ast.Call):
        return None
    f = n.func
    if isinstance(f, ast.Name):
        return ("top", None, f.id)
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        return ("method", None, f.attr) if f.value.id in ("self", "cls") else ("top", f.value.id, f.attr)
    return None


def scan_file(path: Path, dict_funcs: set[tuple]) -> list[tuple[str, str, int, str]]:
    try:
        src = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    out = []
    p = str(path)
    for n in ast.walk(tree):
        if isinstance(n, (ast.If, ast.While, ast.IfExp, ast.Assert)):
            t = n.test
            if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not):
                t = t.operand
            name, key = _callee(t), _call_key(t)
            if key is not None and key in dict_funcs:
                out.append(("V-DICT-TRUTH", p, n.lineno, f"{name}() only returns dicts: any non-empty dict is truthy, "
                                                          "so this test passes whatever it says"))
    if _is_test(path):
        for fn in _funcs(tree):
            if not fn.name.startswith("test"):
                continue
            body = ast.unparse(fn)
            has_assert = any(isinstance(x, ast.Assert) for x in ast.walk(fn)) or "pytest.raises" in body \
                or re.search(r"self\.assert\w+|\bassert_\w+\(|\.fail\(", body)
            if not has_assert:
                out.append(("V-NO-ASSERT", p, fn.lineno, f"{fn.name} has no assert: it cannot fail except by crashing"))
            for c in ast.walk(fn):
                if isinstance(c, ast.Call) and ast.unparse(c.func) == "subprocess.run":
                    if not any(k.arg == "check" for k in c.keywords) and "returncode" not in body:
                        out.append(("V-RC-UNREAD", p, c.lineno, f"{fn.name}: subprocess.run without check=True and "
                                                                "no .returncode read - a failing command passes"))
            if not re.search(r"is_error|\berror\b|\[.ok.\]|\.ok\b|pytest\.raises", body):
                for c in ast.walk(fn):
                    if _callee(c) in ("call_tool", "invoke", "handle", "dispatch"):
                        out.append(("V-ERR-UNREAD", p, c.lineno, f"{fn.name}: result of {_callee(c)}() is never "
                                                                 "checked for is_error/error"))
                        break
    else:
        for fn in _funcs(tree):
            writes = [c for c in ast.walk(fn) if _callee(c) in ("write_text", "write_bytes", "dump", "write")]
            if not writes:
                continue
            said = [a for c in ast.walk(fn) if _callee(c) in ("print", "info", "echo", "log", "emit", "say")
                    for a in c.args] + [r.value for r in ast.walk(fn) if isinstance(r, ast.Return) and r.value]
            claims = [s for a in said for s in ast.walk(a) if isinstance(s, ast.Constant) and isinstance(s.value, str)
                      and CLAIM.search(s.value)]     # only what it SAYS (printed / returned), never its docstring
            body = ast.unparse(fn)
            if claims and not re.search(r"st_size|getsize|\blen\(|\bcount\b", body):
                out.append(("V-OK-UNSIZED", p, claims[0].lineno, f"{fn.name}() writes and says "
                                                                  f"'{CLAIM.search(claims[0].value).group(0)}' but never"
                                                                  " checks what it wrote is non-empty"))
    return out


def scan(paths: list[Path]) -> list[tuple[str, str, int, str]]:
    files = []
    for p in paths:
        files += sorted(p.rglob("*.py")) if p.is_dir() else [p]
    shapes: dict[tuple, set[bool]] = {}
    for f in files:
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            continue
        methods = {id(m) for c in ast.walk(tree) if isinstance(c, ast.ClassDef) for m in c.body
                   if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for fn in _funcs(tree):
            d = _dict_only(fn)
            keys = [("method", None, fn.name)] if id(fn) in methods else [("top", None, fn.name), ("top", f.stem, fn.name)]
            for k in keys:
                shapes.setdefault(k, set()).add(d)
    dict_funcs = {k for k, v in shapes.items() if v == {True}}   # every definition with that key returns only dicts
    out = []
    for f in files:
        out += scan_file(f, dict_funcs)
    return out


# ------------------------------------------------------------------------------------------------------ selftest
VACUOUS_CLI = "import sys\nprint('analyse OK')\n"
HONEST_CLI = ("import sys, pathlib\np = pathlib.Path(sys.argv[1])\n"
              "if not p.exists() or (p.is_file() and p.stat().st_size == 0) or (p.is_dir() and not any(p.iterdir())):\n"
              "    print('NOTHING to analyse'); sys.exit(3)\n"
              "if p.is_dir() and all(f.stat().st_size == 0 for f in p.iterdir()):\n"
              "    print('EMPTY input'); sys.exit(3)\nprint('OK')\n")
PLANT = {
    "grant.py": "def check_grant(actor):\n    if actor == 'x':\n        return {'ok': False, 'why': 'no'}\n"
                "    return {'ok': True}\n\ndef use(actor):\n    if not check_grant(actor):\n        raise SystemExit(1)\n",
    "tests/test_smoke.py": "import subprocess\n\ndef test_runs():\n    subprocess.run(['python', '-c', 'pass'])\n\n"
                           "def test_tool():\n    r = call_tool('x')\n    assert r\n",
    "writer.py": "def save(p, rows):\n    p.write_text('\\n'.join(rows))\n    print('written OK')\n",
}
CLEAN = {
    "grant.py": "def check_grant(actor):\n    return actor != 'x'\n\ndef use(actor):\n    if not check_grant(actor):\n"
                "        raise SystemExit(1)\n",
    "tests/test_smoke.py": "import subprocess\n\ndef test_runs():\n    p = subprocess.run(['python', '-c', 'pass'])\n"
                           "    assert p.returncode == 0\n\ndef test_tool():\n    r = call_tool('x')\n"
                           "    assert not r['is_error']\n",
    "writer.py": "def save(p, rows):\n    p.write_text('\\n'.join(rows))\n    assert p.stat().st_size > 0\n"
                 "    print('written OK')\n",
}


def _write_tree(base: Path, files: dict[str, str]) -> None:
    for rel, txt in files.items():
        f = base / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(txt, encoding="utf-8")


def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "vac.py").write_text(VACUOUS_CLI, encoding="utf-8")
        (base / "hon.py").write_text(HONEST_CLI, encoding="utf-8")
        py = sys.executable
        rv = run_cmd(f'"{py}" "{base / "vac.py"}" "{{path}}"', 30)
        rh = run_cmd(f'"{py}" "{base / "hon.py"}" "{{path}}"', 30)
        check("run: a CLI that says OK on empty input is VACUOUS on all 4 fixtures",
              len(rv) == 4 and all(v.startswith("VACUOUS") for _, v, _ in rv))
        check("run: the vacuous CLI's claim word is named", all("'OK'" in v for _, v, _ in rv))
        check("run: an honest CLI is HONEST on all 4 fixtures", len(rh) == 4 and all(v.startswith("HONEST") for _, v, _ in rh))
        check("judge: exit 0 + 'NOTHING' is honest, exit 0 + silence is vacuous",
              judge(0, "NOTHING to do").startswith("HONEST") and judge(0, "").startswith("VACUOUS"))
        pl, cl = base / "plant", base / "clean"
        _write_tree(pl, PLANT)
        _write_tree(cl, CLEAN)
        fp = scan([pl])
        rules = {r for r, *_ in fp}
        for rule in ("V-DICT-TRUTH", "V-RC-UNREAD", "V-ERR-UNREAD", "V-OK-UNSIZED"):
            check(f"scan: planted {rule} is found", rule in rules)
        (pl / "tests" / "test_noassert.py").write_text("def test_x():\n    print(1)\n", encoding="utf-8")
        check("scan: planted V-NO-ASSERT is found", any(r == "V-NO-ASSERT" for r, *_ in scan([pl])))
        fc = scan([cl])
        check("scan: the clean twins give 0 findings", fc == [])
        if fc:
            print("   ", fc)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "run":
        if "--cmd" not in argv:
            print("run needs --cmd \"... {path} ...\"")
            return 2
        tmpl = argv[argv.index("--cmd") + 1]
        if "{path}" not in tmpl:
            print("the --cmd template must contain {path}")
            return 2
        timeout = float(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 60.0
        rows = run_cmd(tmpl, timeout)
        for name, verdict, tail in rows:
            print(f"{name:15} {verdict:40} {tail}")
        bad = sum(v.startswith("VACUOUS") for _, v, _ in rows)
        print(f"VERDICT: {'VACUOUS' if bad else 'HONEST'} ({bad} of {len(rows)} empty inputs got a silent success)")
        return 1 if bad else 0
    if argv[0] == "scan":
        paths = [Path(a) for a in argv[1:] if not a.startswith("--")]
        if not paths:
            return 2
        found = scan(paths)
        if "--json" in argv:
            print(json.dumps([dict(zip(("rule", "path", "line", "why"), f)) for f in found], indent=1))
        else:
            for r, p, ln, why in found:
                print(f"{r:13} {p}:{ln}  {why}")
            print(f"{len(found)} finding(s)")
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
