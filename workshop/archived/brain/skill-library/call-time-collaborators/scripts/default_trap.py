"""Find parameters whose default is a function or object bound when the module loads (`def fetch(get=http_get)`,
`clock=time.time`), which monkeypatching the module attribute can no longer reach (errata E52, 2026-10-12: tests patched
`http_get` and the real network call still ran, caught only by the offline-test guard).

    python default_trap.py <file or folder> [...]       prints file:line function(param=default); exit 1 if any found

Flagged: a default that is a bare name or attribute chain (`http_get`, `time.time`, `urllib.request.urlopen`) other than
None/True/False, an ALL_CAPS constant, or a name listed with --allow. Not flagged: literals, calls (`field(default=...)`
is a different issue), lambdas. Test files (test_*.py) are skipped: fixtures there are the injection, not the trap.
The fix: `get: Getter | None = None` and `get = get or http_get` inside the body (resolved at call time).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path


def dotted(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else None
    return None


def scan_source(source: str, allow: set[str] = frozenset()) -> list[tuple[int, str, str, str]]:
    """(line, function, parameter, default text) for every load-time-bound default."""
    out: list[tuple[int, str, str, str]] = []
    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        a = fn.args
        positional = a.posonlyargs + a.args
        pairs = list(zip(positional[len(positional) - len(a.defaults):], a.defaults))
        pairs += [(p, d) for p, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]
        for param, default in pairs:
            name = dotted(default)
            if name is None or name in ("None", "True", "False") or name in allow:
                continue
            if name == param.arg:
                continue                                       # `item=item`: the loop-variable capture idiom
            last = name.rsplit(".", 1)[-1]
            if last.isupper() or (last.upper() == last and "_" in last):
                continue                                       # a constant, not a collaborator
            out.append((default.lineno, fn.name, param.arg, name))
    return sorted(out)


def _selftest() -> bool:
    """Planted load-time defaults in synthetic source (and one temp folder); writes nothing outside the temp dir."""
    import shutil
    import tempfile
    ok: dict[str, bool] = {}
    hits = scan_source("def fetch(url, get=http_get):\n    return get(url)\n")
    ok["planted get=http_get is flagged"] = [(h[1], h[2], h[3]) for h in hits] == [("fetch", "get", "http_get")]
    ok["planted clock=time.time (kw-only) is flagged"] = \
        [h[3] for h in scan_source("def f(*, clock=time.time):\n    pass\n")] == ["time.time"]
    ok["None/True/literal/call/lambda defaults pass"] = scan_source(
        "def f(a=None, b=True, c=3, d='x', e=g(), h=lambda: 1):\n    pass\n") == []
    ok["ALL_CAPS constants pass"] = scan_source("def f(n=MAX_N, t=cfg.TIMEOUT):\n    pass\n") == []
    ok["item=item capture idiom passes"] = scan_source("def f(item=item):\n    pass\n") == []
    ok["--allow list suppresses a name"] = scan_source("def f(get=http_get):\n    pass\n", {"http_get"}) == []
    tmp = tempfile.mkdtemp(prefix="ctc_selftest_")
    try:
        d = Path(tmp)
        (d / "mod.py").write_text("def f(get=http_get):\n    pass\n", encoding="utf-8")
        (d / "test_mod.py").write_text("def f(get=http_get):\n    pass\n", encoding="utf-8")
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([tmp])
        out = buf.getvalue()
        ok["folder run exits 1, reports mod.py, skips test_*.py"] = (
            rc == 1 and "mod.py:1 f(get=http_get)" in out and "test_mod.py" not in out
            and "1 file(s): 1 load-time default(s)" in out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    allow = set(argv[argv.index("--allow") + 1].split(",")) if "--allow" in argv else set()
    paths: list[Path] = []
    for a in (x for i, x in enumerate(argv) if not x.startswith("--") and (i == 0 or argv[i - 1] != "--allow")):
        p = Path(a)
        paths += sorted(f for f in p.rglob("*.py") if not f.name.startswith("test_")) if p.is_dir() else [p]
    if not paths:
        print(__doc__)
        return 2
    found = 0
    for p in paths:
        try:
            hits = scan_source(p.read_text(encoding="utf-8", errors="replace"), allow)
        except SyntaxError:
            continue
        for line, fn, param, default in hits:
            found += 1
            print(f"{p}:{line} {fn}({param}={default})")
    print(f"{len(paths)} file(s): {found} load-time default(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
