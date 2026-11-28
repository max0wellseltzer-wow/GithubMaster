"""cross-repo-reuse: list every place one repo reaches into another repo's internals, so a refactor in the provider
fails loudly in the consumer instead of silently.

A workspace is a root git repo whose sub-folders may be repos of their own (submodules, or any folder with .git).
The scan parses every .py file (AST, nothing is imported) and reports, per consumer repo -> provider repo:
    PRIVATE_IMPORT   from screener.fast.report import _AND        (a _name, or a module path with a _segment)
    PRIVATE_ATTR     report._helper(...) on a module imported from another repo
    BY_PATH          spec_from_file_location / run_path / SourceFileLoader / sys.path.insert naming another repo's
                     folder or file (string pieces are joined and checked on disk)
    NEW_BYPASS       Latest.__new__(Latest): builds a provider object without its constructor
Public imports of another repo (from tv_core import chain) are counted, not listed: that is the intended surface.

    python xrepo_imports.py scan ROOT [--consumer tv-blend] [--json] [--skip DIR ...]
    python xrepo_imports.py contract ROOT --consumer tv-blend [--file tv_blend/ask.py]   # a pinning test template
    python xrepo_imports.py --selftest
"""
from __future__ import annotations

import ast
import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

SKIP = {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache", ".ruff_cache", ".pytest_cache",
        "ideas", "rescued", "SESSION_DUMPS", "Claude outputs", ".claude", "data", "build", "dist", "site-packages"}
LOADERS = {"spec_from_file_location", "run_path", "SourceFileLoader", "load_source"}


PUBLIC_UNDERSCORE = {"_make", "_asdict", "_replace", "_fields", "_field_defaults"}   # namedtuple's public API


def private(name: str) -> bool:
    return (name.startswith("_") and not (name.startswith("__") and name.endswith("__"))
            and name not in PUBLIC_UNDERSCORE)


def repos(root: Path) -> dict[str, Path]:
    """'root' plus every direct sub-folder that is a project: a git repo (.git dir or file), or a folder with its own
    check.bat / check.sh / pyproject.toml (Autotrade's tv-lens and tv-forge live in the root repo but are projects)."""
    out = {"root": root}
    marks = (".git", "check.bat", "check.sh", "pyproject.toml")
    for d in sorted(root.iterdir()):
        if d.is_dir() and d.name not in SKIP and any((d / m).exists() for m in marks):
            out[d.name] = d
    return out


def py_files(base: Path, stop: set[Path], skip: set[str]):
    for p in sorted(base.iterdir()):
        if p.name in skip or p in stop:
            continue
        if p.is_dir():
            yield from py_files(p, stop, skip)
        elif p.suffix == ".py":
            yield p


def top_names(repo: Path, stop: set[Path], skip: set[str]) -> set[str]:
    """Importable top-level names a repo provides: packages/modules at its root, under src/, and its tools/ etc.
    folders' modules are NOT top-level (they are loaded by path), so only root-level and src/ count."""
    names = set()
    for base in (repo, repo / "src"):
        if not base.is_dir():
            continue
        for p in base.iterdir():
            if p in stop or p.name in skip:
                continue
            if p.is_dir() and (p / "__init__.py").is_file():
                names.add(p.name)
            elif p.suffix == ".py" and p.stem not in ("setup", "conftest", "noxfile"):
                names.add(p.stem)
    return names


def owner(path: Path, rmap: dict[str, Path]) -> str:
    best = "root"
    for name, r in rmap.items():
        if name != "root" and (path == r or r in path.parents):
            best = name
    return best


def _strings(node) -> list[str]:
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def scan(root: Path, skip: set[str] | None = None) -> dict:
    root = root.resolve()
    skip = SKIP | set(skip or ())
    rmap = repos(root)
    subs = {p for n, p in rmap.items() if n != "root"}
    provides: dict[str, set[str]] = {}
    for n, r in rmap.items():
        provides[n] = top_names(r, subs - {r}, skip)
    who = defaultdict(set)
    for n, names in provides.items():
        for t in names:
            who[t].add(n)
    rows, public = [], Counter()
    for n, r in rmap.items():
        for f in py_files(r, subs - {r}, skip):
            try:
                tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"), filename=str(f))
            except SyntaxError:
                continue
            rel = f.relative_to(root).as_posix()
            foreign_mods: dict[str, str] = {}          # local alias -> provider repo
            foreign_objs: dict[str, str] = {}

            def prov(mod: str | None) -> str | None:
                if not mod:
                    return None
                owners = who.get(mod.split(".")[0], set())
                return None if (not owners or n in owners) else sorted(owners)[0]

            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.level == 0:
                    p = prov(node.module)
                    if not p:
                        continue
                    for a in node.names:
                        foreign_objs[a.asname or a.name] = p
                        foreign_mods[a.asname or a.name] = p
                        segs = node.module.split(".")
                        if private(a.name) or any(private(s) for s in segs):
                            rows.append(("PRIVATE_IMPORT", n, p, rel, node.lineno, f"{node.module}.{a.name}"))
                        else:
                            public[(n, p)] += 1
                elif isinstance(node, ast.Import):
                    for a in node.names:
                        p = prov(a.name)
                        if not p:
                            continue
                        foreign_mods[a.asname or a.name.split(".")[0]] = p
                        if any(private(s) for s in a.name.split(".")):
                            rows.append(("PRIVATE_IMPORT", n, p, rel, node.lineno, a.name))
                        else:
                            public[(n, p)] += 1
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and private(node.attr):
                    base = node.value
                    while isinstance(base, ast.Attribute):
                        base = base.value
                    if isinstance(base, ast.Name) and base.id in foreign_mods and isinstance(node.ctx, ast.Load):
                        rows.append(("PRIVATE_ATTR", n, foreign_mods[base.id], rel, node.lineno, ast.unparse(node)))
                if isinstance(node, ast.Call):
                    fn = node.func
                    fname = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
                    if fname == "__new__" and isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) \
                            and fn.value.id in foreign_objs:
                        rows.append(("NEW_BYPASS", n, foreign_objs[fn.value.id], rel, node.lineno, ast.unparse(node)))
                    is_syspath = (isinstance(fn, ast.Attribute) and fname in ("insert", "append")
                                  and ast.unparse(fn.value) == "sys.path")
                    if fname in LOADERS or is_syspath:
                        strs = [s for a in node.args for s in _strings(a)]
                        target = _by_path_target(strs, root, rmap, n)
                        if target:
                            rows.append(("BY_PATH", n, target, rel, node.lineno, ast.unparse(node)[:110]))
    return {"repos": sorted(rmap), "rows": [dict(zip(("kind", "consumer", "provider", "file", "line", "what"), r))
                                            for r in sorted(set(rows), key=lambda r: (r[1], r[2], r[3], r[4]))],
            "public": {f"{a} -> {b}": c for (a, b), c in sorted(public.items())}}


def _by_path_target(strs: list[str], root: Path, rmap: dict[str, Path], me: str) -> str | None:
    """Which other repo a by-path load reaches: a string naming a repo folder, or string pieces that join into a
    path that exists under the root and belongs to another repo."""
    for s in strs:
        head = s.replace("\\", "/").strip("/").split("/")[0]
        if head in rmap and head != me and head != "root":
            return head
    pieces = [s.replace("\\", "/").strip("/") for s in strs if s and "{" not in s]
    for i in range(len(pieces)):
        for j in range(len(pieces), i, -1):
            cand = root.joinpath(*pieces[i:j])
            if cand.exists():
                o = owner(cand.resolve(), {k: v.resolve() for k, v in rmap.items()})
                if o != me:
                    return o
    return None


def render(res: dict, consumer: str | None = None) -> str:
    rows = [r for r in res["rows"] if consumer in (None, r["consumer"])]
    out = [f"{r['kind']:15} {r['consumer']} -> {r['provider']:12} {r['file']}:{r['line']}  {r['what']}" for r in rows]
    kinds = Counter(r["kind"] for r in rows)
    pairs = Counter(f"{r['consumer']}->{r['provider']}" for r in rows)
    out.append(f"[cross-repo-reuse] {len(rows)} cross-project internals uses over {len(res['repos'])} projects: "
               + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + " | by pair: "
               + ", ".join(f"{k} {v}" for k, v in pairs.most_common()))
    return "\n".join(out)


def contract(res: dict, consumer: str, file: str | None = None) -> str:
    rows = [r for r in res["rows"] if r["consumer"] == consumer and (file is None or r["file"].endswith(file))]
    lines = ['"""Consumer-side contract: the provider internals this repo relies on (generated by cross-repo-reuse;',
             'fill the PINNED values once, from the provider version you built against). A failure here means a',
             'provider refactor changed something this repo reaches into: update the consumer in the same change."""',
             "import importlib", "import inspect", "", "", "PINNED = {"]
    for r in rows:
        if r["kind"] == "PRIVATE_IMPORT":
            mod, _, name = r["what"].rpartition(".")
            lines.append(f'    ("{mod}", "{name}"): None,   # {r["file"]}:{r["line"]}  signature or value repr')
    lines += ["}", "", "", "def test_private_names_still_exist_with_pinned_shape():",
              "    for (mod, name), pinned in PINNED.items():",
              "        obj = getattr(importlib.import_module(mod), name)",
              "        shape = str(inspect.signature(obj)) if callable(obj) else repr(obj)",
              "        assert pinned is None or shape == pinned, f'{mod}.{name}: {shape} != {pinned}'"]
    others = [r for r in rows if r["kind"] != "PRIVATE_IMPORT"]
    if others:
        lines += ["", "", "# Also pin by hand (not importable by name):"]
        lines += [f"#   {r['kind']} {r['file']}:{r['line']}  {r['what']}" for r in others]
        lines += ["#   BY_PATH: assert the loaded file exists and exposes the names you call.",
                  "#   NEW_BYPASS: assert the attributes you set by hand are still the ones __init__ sets.",
                  "#   Shared keys (e.g. sha256('saved-screen:' + cond)): compute them via BOTH code paths and assert equal."]
    return "\n".join(lines)


def _selftest() -> int:
    ok: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="xrepo_selftest_") as t:
        root = Path(t)
        files = {
            "tools/charge.py": "def charge(): return 1\n",
            "prov/.git/HEAD": "ref: x\n",
            "prov/screener/__init__.py": "",
            "prov/screener/report.py": "_AND = ' AND '\ndef parse(): pass\ndef _helper(): pass\n",
            "prov/screener/_private_mod.py": "X = 1\n",
            "prov/screener/latest.py": "class Latest:\n    def __init__(self, p): self.p = p\n",
            "prov/screener/bars.py": "import collections\nBar = collections.namedtuple('Bar', 'a b')\n",
            "cons/blend/nt.py": "from screener import bars\nb = bars.Bar._make([1, 2])\n",
            "prov/screener/own.py": "from screener.report import _AND\n",
            "cons/.git/HEAD": "ref: x\n",
            "cons/blend/__init__.py": "",
            "cons/blend/ask.py": (
                "import importlib.util, sys\nfrom pathlib import Path\nROOT = Path(__file__).parents[2]\n"
                "from screener.report import _AND, parse\nfrom screener import report\n"
                "import screener._private_mod\nfrom screener.latest import Latest\n"
                "spec = importlib.util.spec_from_file_location('charge', ROOT / 'tools' / 'charge.py')\n"
                "sys.path.insert(0, str(ROOT / 'prov'))\nlt = Latest.__new__(Latest)\nx = report._helper()\n"
                "from blend import _mine\n"),
            "cons/blend/_mine.py": "",
            "lensy/check.bat": "@echo off\n",
            "lensy/lens/__init__.py": "",
            "lensy/lens/core.py": "def _inner(): pass\n",
            "cons/blend/view.py": "from lens.core import _inner\n",
        }
        for k, v in files.items():
            (root / k).parent.mkdir(parents=True, exist_ok=True)
            (root / k).write_text(v, encoding="utf-8")
        res = scan(root)
        got = {(r["kind"], r["provider"], r["what"].split("(")[0][:40]) for r in res["rows"] if r["consumer"] == "cons"}
        kinds = Counter(r["kind"] for r in res["rows"] if r["consumer"] == "cons")
        ok["projects found: root, prov, cons, and lensy (check.bat, no .git)"] = (
            res["repos"] == ["cons", "lensy", "prov", "root"])
        ok["private import from a non-git project folder is listed"] = (
            ("PRIVATE_IMPORT", "lensy", "lens.core._inner") in got)
        ok["private name import _AND is listed"] = ("PRIVATE_IMPORT", "prov", "screener.report._AND") in got
        ok["private module import screener._private_mod is listed"] = any(
            k == "PRIVATE_IMPORT" and w.startswith("screener._private_mod") for k, _, w in got)
        ok["module._helper attribute use is listed"] = any(k == "PRIVATE_ATTR" for k, _, _ in got)
        ok["namedtuple _make is public API, not listed"] = not any("_make" in w for _, _, w in got)
        ok["by-path load of root tools/charge.py is listed as provider root"] = any(
            k == "BY_PATH" and p == "root" for k, p, _ in got)
        ok["sys.path.insert of another repo's folder is listed"] = any(k == "BY_PATH" and p == "prov" for k, p, _ in got)
        ok["Latest.__new__ bypass is listed"] = kinds["NEW_BYPASS"] == 1
        ok["public import (parse, report) is counted, not listed"] = (res["public"].get("cons -> prov", 0) >= 2 and
                                                                      not any("parse" in w for _, _, w in got))
        ok["a repo's own private import is not listed"] = not any(r["consumer"] == "prov" for r in res["rows"]) \
            and not any("_mine" in w for _, _, w in got)
        c = contract(res, "cons")
        ok["contract template pins _AND and mentions the bypass"] = '("screener.report", "_AND")' in c and "NEW_BYPASS" in c
        compile(c, "contract", "exec")
        ok["contract template is valid python"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"[cross-repo-reuse] selftest {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    if len(argv) < 2 or argv[0] not in ("scan", "contract"):
        print(__doc__)
        return 2
    root = Path(argv[1])
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    skip = {argv[i + 1] for i, a in enumerate(argv) if a == "--skip" and i + 1 < len(argv)}
    res = scan(root, skip)
    if argv[0] == "contract":
        if not opt("--consumer"):
            print("contract needs --consumer REPO")
            return 2
        print(contract(res, opt("--consumer"), opt("--file")))
        return 0
    if "--json" in argv:
        print(json.dumps(res, indent=1))
    else:
        print(render(res, opt("--consumer")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
