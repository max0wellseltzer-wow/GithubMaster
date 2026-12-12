"""code-kaleidoscope: look at Python code through many lenses, each a small AST or text measurement that points at a
place where a real bug of a known kind could hide. Every lens proves itself in the selftest: it must fire on a planted
bad snippet and stay silent on its clean twin, or its findings are not worth reading.

    python kaleidoscope.py PATH [PATH...] [--lens a,b] [--list] [--json] [--max N] [--refs DIR]
    python kaleidoscope.py --selftest

PATH: files or folders (tests, .git, __pycache__, venv folders are walked only for the lenses that need tests).
--refs DIR: where errata.md / DECISIONS.md live, for the ghost lens (default: walk up from each file).
Stdlib only. Findings are places to look, not verdicts."""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache", ".ruff_cache", "build", "dist"}


@dataclass
class Finding:
    lens: str
    path: str
    line: int
    what: str


@dataclass
class Unit:
    path: Path
    src: str
    tree: ast.AST
    lines: list[str]
    is_test: bool
    doc_lines: frozenset[int] = frozenset()       # every line inside a docstring, computed once per file


def _units(paths: list[Path]) -> list[Unit]:
    out = []
    files: list[Path] = []
    for p in paths:
        if p.is_file() and p.suffix == ".py":
            files.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*.py")):
                if not SKIP_DIRS & set(f.parts):
                    files.append(f)
    for f in files:
        try:
            src = f.read_text(encoding="utf-8")
            tree = ast.parse(src)
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue
        name = f.name
        out.append(Unit(f, src, tree, src.splitlines(), name.startswith("test_") or "tests" in f.parts,
                        _docstring_lines(tree)))
    return out


def _docstring_lines(tree: ast.AST) -> frozenset[int]:
    lines: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                lines.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return frozenset(lines)


def _funcs(tree: ast.AST):
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield n


def _is_bool_expr(e: ast.AST | None) -> bool:
    if e is None:
        return False
    if isinstance(e, ast.Constant):
        return isinstance(e.value, bool)
    if isinstance(e, (ast.Compare, ast.BoolOp)) or (isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not)):
        return True
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in ("bool", "all", "any", "isinstance"):
        return True
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute) and (
            e.func.attr.startswith(("is", "has", "exists", "startswith", "endswith")) or e.func.attr == "match"):
        return True
    return isinstance(e, ast.IfExp) and _is_bool_expr(e.body) and _is_bool_expr(e.orelse)


def _writes(fn: ast.AST) -> str | None:
    """A write the function performs (open in w/a/x mode, write_text/bytes, unlink, rename, mkdir, rmtree)."""
    for n in ast.walk(fn):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
        if name in ("write_text", "write_bytes", "unlink", "rmtree", "rename", "replace", "mkdir", "rmdir", "remove"):
            if name == "replace" and isinstance(f, ast.Attribute) and isinstance(f.value, ast.Constant):
                continue                                    # "x".replace(...) is a string method
            if name == "replace" and len(n.args) == 2:
                continue                                    # str.replace(old, new)
            return name
        if name == "open":
            mode = n.args[1] if len(n.args) > 1 else next((k.value for k in n.keywords if k.arg == "mode"), None)
            if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and set(mode.value) & set("wax"):
                return f"open(..., {mode.value!r})"
    return None


# --------------------------------------------------------------------------------------------- the lenses
def lens_liar(units: list[Unit], ctx: dict) -> list[Finding]:
    """Names that lie: is_/has_/can_/should_ functions that return something not boolean; get_/read_/load_/check_/
    find_/peek_ functions that write to disk. A reader trusts the name, not the body."""
    out = []
    for u in units:
        if u.is_test:
            continue
        for fn in _funcs(u.tree):
            n = fn.name.lstrip("_")
            rets = [r for r in ast.walk(fn) if isinstance(r, ast.Return)]
            if re.match(r"(is|has|can|should)_", n) and rets:
                bad = [r for r in rets if r.value is not None and not _is_bool_expr(r.value)
                       and not (isinstance(r.value, ast.Name) and r.value.id in ("ok", "found", "result", "flag"))]
                if bad:
                    out.append(Finding("liar", str(u.path), bad[0].lineno,
                                       f"{fn.name}() promises a yes/no but returns {ast.unparse(bad[0].value)[:50]}"))
            if re.match(r"(get|read|load|check|find|peek|show|list|count)_?", n) and not n.startswith(("checkpoint",)):
                w = _writes(fn)
                if w:
                    out.append(Finding("liar", str(u.path), fn.lineno, f"{fn.name}() sounds read-only but calls {w}"))
    return out


ID_RX = re.compile(r"\b(E|D|GT)(\d{1,4})\b")


_IDS: dict = {}


def _ids_in(path: Path, prefix: str) -> set[int] | None:
    if (path, prefix) not in _IDS:                  # each errata.md / DECISIONS.md is read once per run
        _IDS[(path, prefix)] = _ids_uncached(path, prefix)
    return _IDS[(path, prefix)]


def _ids_uncached(path: Path, prefix: str) -> set[int] | None:
    if not path.exists():
        return None
    rx = re.compile(r"^\s*-\s*E(\d+)\b", re.M) if prefix == "E" else \
        re.compile(r"^\|\s*D(\d+)\s*\|", re.M) if prefix == "D" else re.compile(r"\bGT(\d+)\b")
    return {int(x) for x in rx.findall(path.read_text(encoding="utf-8", errors="replace"))}


def _find_up(start: Path, name: str, stop: Path | None) -> Path | None:
    for d in [start, *start.parents]:
        if (d / name).exists():
            return d / name
        if stop and d == stop:
            break
    return None


def lens_ghost(units: list[Unit], ctx: dict) -> list[Finding]:
    """Ghost citations: comments and docstrings citing an erratum (E77) or decision (D161) that the nearest
    errata.md / DECISIONS.md does not contain - a renumber, a typo, or a record that was never written."""
    out = []
    refs = ctx.get("refs")
    for u in units:
        base = u.path.parent
        e_file = (Path(refs) / "errata.md") if refs else _find_up(base, "errata.md", None)
        d_file = (Path(refs) / "DECISIONS.md") if refs else _find_up(base, "DECISIONS.md", None)
        known = {"E": _ids_in(e_file, "E") if e_file else None, "D": _ids_in(d_file, "D") if d_file else None}
        for i, line in enumerate(u.lines, 1):
            s = line.strip()
            if not (s.startswith("#") or "#" in line or '"""' in line or s.startswith(("-", "*")) or _in_docstring(u, i)):
                continue
            for kind, num in ID_RX.findall(line):
                ids = known.get(kind)
                if ids and int(num) not in ids and int(num) <= max(ids) + 50:
                    home = _elsewhere(e_file, int(num)) if kind == "E" and e_file else []
                    where = (f"; it is {', '.join(home)}'s E{num}: name the project in the citation" if home
                             else "; no project's errata.md holds it")
                    out.append(Finding("ghost", str(u.path), i, f"cites {kind}{num}, which "
                                       f"{'errata.md' if kind == 'E' else 'DECISIONS.md'} next to it does not hold"
                                       f"{where if kind == 'E' else ''}"))
    return out


def _elsewhere(e_file: Path, num: int) -> list[str]:
    """Sibling projects (folders next to this one's project) whose own errata.md holds E<num>."""
    project = e_file.parent
    hits = []
    for sib in sorted(project.parent.glob("*/errata.md")):
        if sib != e_file:
            ids = _ids_in(sib, "E")
            if ids and num in ids:
                hits.append(sib.parent.name)
    return hits


def _in_docstring(u: Unit, lineno: int) -> bool:
    return lineno in u.doc_lines


def lens_clamp(units: list[Unit], ctx: dict) -> list[Finding]:
    """Edge clamps: min(<index>, len(x) - 1) or max(0, ...) around a computed index. An out-of-range target lands on
    the first/last element without a word - the E82 bug (20% of real trades pinned to a stock's edge day)."""
    out = []
    for u in units:
        if u.is_test:
            continue
        for fn in _funcs(u.tree):
            guarded = _bounds_guards(fn)
            for n in ast.walk(fn):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("min", "max") \
                        and len(n.args) == 2:
                    txt = ast.unparse(n)
                    m = re.search(r"len\(([^)]*)\)\s*-\s*1", txt)
                    if m and re.search(r"bisect|index|find|searchsorted|\bi\b|pos", txt) and m.group(1) not in guarded:
                        out.append(Finding("clamp", str(u.path), n.lineno,
                                           f"{txt[:70]}: an index past the end silently becomes the last element"))
    return out


def _bounds_guards(fn: ast.AST) -> set[str]:
    """Containers whose first AND last element the function compares against (x[0] <= t <= x[-1] or a not of it):
    a clamp on such a container is guarded, not silent."""
    out = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Compare):
            subs = [ast.unparse(s.value) for s in ast.walk(n) if isinstance(s, ast.Subscript)
                    and isinstance(s.slice, (ast.Constant, ast.UnaryOp))
                    and ast.unparse(s.slice) in ("0", "-1")]
            first = {ast.unparse(s.value) for s in ast.walk(n) if isinstance(s, ast.Subscript) and ast.unparse(s.slice) == "0"}
            last = {ast.unparse(s.value) for s in ast.walk(n) if isinstance(s, ast.Subscript) and ast.unparse(s.slice) == "-1"}
            out |= (first & last) if subs else set()
    return out


def lens_race(units: list[Unit], ctx: dict) -> list[Finding]:
    """Check-then-act: a function that asks exists()/is_file() about a path and later opens, writes or deletes it,
    with nothing atomic in between - another process can change the answer (TOCTOU; tv-forge E42/E43)."""
    out = []
    for u in units:
        if u.is_test:
            continue
        for fn in _funcs(u.tree):
            checks = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                      and n.func.attr in ("exists", "is_file", "isfile") ]
            if not checks:
                continue
            w = _writes(fn)
            if w and w not in ("mkdir",) and "lock" not in ast.unparse(fn).lower():   # mkdir(exist_ok) is idempotent
                out.append(Finding("race", str(u.path), checks[0].lineno,
                                   f"{fn.name}() checks {ast.unparse(checks[0])[:40]} then calls {w} without a lock"))
    return out


def lens_clock(units: list[Unit], ctx: dict) -> list[Finding]:
    """Clock traps: datetime.now()/today() with no timezone, datetime.utcnow() (naive, deprecated), date.today()
    (local calendar) - the class behind 19 time errata across six projects."""
    out = []
    for u in units:
        for n in ast.walk(u.tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                t = ast.unparse(n.func)
                if t.endswith("datetime.utcnow") or t == "utcnow":
                    out.append(Finding("clock", str(u.path), n.lineno, "utcnow() is naive: use now(timezone.utc)"))
                elif t.endswith(("datetime.now", "datetime.today")) and not n.args and not n.keywords:
                    out.append(Finding("clock", str(u.path), n.lineno, f"{t}() without tz: local, naive time"))
                elif t.endswith("date.today"):
                    out.append(Finding("clock", str(u.path), n.lineno, "date.today() is the LOCAL date, not UTC"))
    return out


def lens_echo(units: list[Unit], ctx: dict) -> list[Finding]:
    """Echoes that drifted: a module constant NAME = 7 while a comment or docstring in the same file says NAME = 5
    (or 'NAME=5', 'NAME (5)'): the prose and the code tell two different stories."""
    out = []
    for u in units:
        consts = {}
        for n in u.tree.body if isinstance(u.tree, ast.Module) else []:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                    and isinstance(n.value, ast.Constant) and isinstance(n.value.value, (int, float)) \
                    and not isinstance(n.value.value, bool) and n.targets[0].id.isupper():
                consts[n.targets[0].id] = (n.value.value, n.lineno)
        for name, (val, ln) in consts.items():
            rx = re.compile(rf"\b{re.escape(name)}\s*(?:=|\()\s*(-?\d+(?:\.\d+)?)")
            for i, line in enumerate(u.lines, 1):
                if i == ln or not ("#" in line or _in_docstring(u, i)):
                    continue
                for m in rx.finditer(line):
                    if float(m.group(1)) != float(val):
                        out.append(Finding("echo", str(u.path), i,
                                           f"says {name} = {m.group(1)} but line {ln} sets it to {val}"))
    return out


PAIRS = [("load", "save"), ("read", "write"), ("encode", "decode"), ("to", "from"), ("serialize", "deserialize"),
         ("pack", "unpack"), ("parse", "render"), ("open", "close"), ("acquire", "release"), ("claim", "release"),
         ("dumps", "loads"), ("compress", "decompress"), ("push", "pop")]


def lens_twins(units: list[Unit], ctx: dict) -> list[Finding]:
    """Missing mirrors: load_x without save_x, encode_x without decode_x, to_x without from_x... and for pairs that
    both exist, whether any test calls both (a round-trip test is the cheapest strong test there is)."""
    out = []
    defs: dict[str, tuple[str, int]] = {}
    for u in units:
        if u.is_test:
            continue
        for fn in _funcs(u.tree):
            defs.setdefault(fn.name, (str(u.path), fn.lineno))
    test_text = "\n".join(u.src for u in units if u.is_test)
    seen = set()
    for name, (path, ln) in sorted(defs.items()):
        for a, b in PAIRS:
            for x, y in ((a, b), (b, a)):
                m = re.fullmatch(rf"(_?){x}_(\w+)", name)
                if not m:
                    continue
                mirror = f"{m.group(1)}{y}_{m.group(2)}"
                key = tuple(sorted((name, mirror)))
                if key in seen:
                    continue
                seen.add(key)
                if mirror not in defs:
                    if x in ("load", "encode", "serialize", "pack", "compress", "acquire", "claim", "dumps", "to"):
                        out.append(Finding("twins", path, ln, f"{name}() has no {mirror}(): is the format one-way?"))
                elif test_text and not re.search(rf"\b{re.escape(name)}\b[\s\S]{{0,800}}\b{re.escape(mirror)}\b|"
                                                 rf"\b{re.escape(mirror)}\b[\s\S]{{0,800}}\b{re.escape(name)}\b",
                                                 test_text):
                    out.append(Finding("twins", path, ln, f"{name}()/{mirror}() exist but no test round-trips them"))
    return out


def lens_hollow(units: list[Unit], ctx: dict) -> list[Finding]:
    """Hollow success: a function whose every return is the same success constant (True, 0, 'OK', 'PASS') while it
    also swallows exceptions - it can say success after doing nothing (13 vacuous-success errata)."""
    out = []
    ok = (True, 0, "OK", "PASS", "ok", "pass")
    for u in units:
        if u.is_test:
            continue
        for fn in _funcs(u.tree):
            rets = [r for r in ast.walk(fn) if isinstance(r, ast.Return)]
            vals = {r.value.value if isinstance(r.value, ast.Constant) else object() for r in rets if r.value is not None}
            swallow = any(isinstance(h, ast.ExceptHandler) and (h.type is None or ast.unparse(h.type) in
                                                                ("Exception", "BaseException"))
                          for h in ast.walk(fn))
            if rets and len(vals) == 1 and next(iter(vals)) in ok and swallow:
                out.append(Finding("hollow", str(u.path), fn.lineno,
                                   f"{fn.name}() always returns {next(iter(vals))!r} and swallows exceptions"))
    return out


SHADOWED = {"list", "dict", "set", "id", "type", "input", "sum", "min", "max", "len", "str", "int", "float", "open",
            "filter", "map", "format", "hash", "iter", "next", "range", "zip", "all", "any", "round", "bytes"}


def lens_shadow(units: list[Unit], ctx: dict) -> list[Finding]:
    """Shadows: a parameter or local named like a builtin (list, id, type, sum, open...). The next line that means
    the builtin gets the variable instead."""
    out = []
    for u in units:
        for fn in _funcs(u.tree):
            names = [a.arg for a in fn.args.args + fn.args.kwonlyargs]
            names += [t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)]
            bad = sorted(set(names) & SHADOWED)
            if bad:
                out.append(Finding("shadow", str(u.path), fn.lineno, f"{fn.name}() shadows builtin(s): {', '.join(bad)}"))
    return out


def lens_mutable(units: list[Unit], ctx: dict) -> list[Finding]:
    """Shared defaults: def f(x=[]) / ={} / =set(): one object shared by every call, so state leaks between calls."""
    out = []
    for u in units:
        for fn in _funcs(u.tree):
            for d in fn.args.defaults + [d for d in fn.args.kw_defaults if d is not None]:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)) or (isinstance(d, ast.Call) and isinstance(d.func, ast.Name)
                                                                     and d.func.id in ("list", "dict", "set")):
                    out.append(Finding("mutable", str(u.path), fn.lineno, f"{fn.name}() has a mutable default "
                                       f"{ast.unparse(d)}: shared across calls"))
    return out


def lens_floateq(units: list[Unit], ctx: dict) -> list[Finding]:
    """Exact float equality in non-test code: x == 0.1, total != 1.0. Rounding makes these flip silently."""
    out = []
    for u in units:
        if u.is_test:
            continue
        for n in ast.walk(u.tree):
            if isinstance(n, ast.Compare) and any(isinstance(o, (ast.Eq, ast.NotEq)) for o in n.ops):
                for c in [n.left, *n.comparators]:
                    if isinstance(c, ast.Constant) and isinstance(c.value, float) and c.value not in (0.0,):
                        out.append(Finding("floateq", str(u.path), n.lineno, f"exact float compare: {ast.unparse(n)[:60]}"))
                        break
    return out


def lens_fossil(units: list[Unit], ctx: dict) -> list[Finding]:
    """Fossils: TODO / FIXME / XXX / HACK comments, aged with git blame when the file is in a repo - the oldest
    promises the code still makes and nobody kept."""
    out = []
    budget = ctx.get("blame_budget", 40)            # git blame is slow: age at most 40 fossils per run
    for u in units:
        hits = [(i, ln) for i, ln in enumerate(u.lines, 1) if re.search(r"#.*\b(TODO|FIXME|XXX|HACK)\b", ln)]
        for i, ln in hits:
            age = _blame_date(u.path, i) if budget > 0 else None
            budget -= 1
            out.append(Finding("fossil", str(u.path), i, f"{'since ' + age + ': ' if age else ''}{ln.strip()[:70]}"))
    return out


def _blame_date(path: Path, line: int) -> str | None:
    try:
        r = subprocess.run(["git", "blame", "-L", f"{line},{line}", "--date=short", "--", path.name],
                           cwd=path.parent, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"\d{4}-\d{2}-\d{2}", r.stdout) if r.returncode == 0 else None
    return m.group(0) if m else None


LENSES = {"liar": lens_liar, "ghost": lens_ghost, "clamp": lens_clamp, "race": lens_race, "clock": lens_clock,
          "echo": lens_echo, "twins": lens_twins, "hollow": lens_hollow, "shadow": lens_shadow,
          "mutable": lens_mutable, "floateq": lens_floateq, "fossil": lens_fossil}


def look(paths: list[Path], lenses: list[str] | None = None, refs: str | None = None) -> list[Finding]:
    units = _units(paths)
    ctx = {"refs": refs}
    found: list[Finding] = []
    for name in lenses or list(LENSES):
        found += LENSES[name](units, ctx)
    return found


# --------------------------------------------------------------------------------------------- selftest
PLANTS = {
    "liar": ("def is_ready(x):\n    return x.count\n\ndef get_cfg(p):\n    p.write_text('x')\n    return 1\n",
             "def is_ready(x):\n    return x.count > 0\n\ndef get_cfg(p):\n    return p.read_text()\n"),
    "clamp": ("from bisect import bisect_left\ndef pick(ts, t):\n    return min(bisect_left(ts, t), len(ts) - 1)\n",
              "from bisect import bisect_left\ndef pick(ts, t):\n    i = bisect_left(ts, t)\n    return i if i < len(ts) else None\n"),
    "race": ("def save(p):\n    if not p.exists():\n        p.write_text('x')\n",
             "def save(p):\n    with open(p, 'x') as fh:\n        fh.write('x')\n"),
    "clock": ("from datetime import datetime\ndef stamp():\n    return datetime.now()\n",
              "from datetime import datetime, timezone\ndef stamp():\n    return datetime.now(timezone.utc)\n"),
    "echo": ('LIMIT = 7\ndef f():\n    """Stops at LIMIT = 5 bars."""\n    return LIMIT\n',
             'LIMIT = 7\ndef f():\n    """Stops at LIMIT = 7 bars."""\n    return LIMIT\n'),
    "twins": ("def encode_row(r):\n    return str(r)\n", "def encode_row(r):\n    return str(r)\ndef decode_row(s):\n    return s\n"),
    "hollow": ("def sync():\n    try:\n        work()\n    except Exception:\n        pass\n    return True\n",
               "def sync():\n    try:\n        work()\n    except Exception:\n        return False\n    return True\n"),
    "shadow": ("def total(list):\n    return sum(list)\n", "def total(values):\n    return sum(values)\n"),
    "mutable": ("def add(x, acc=[]):\n    acc.append(x)\n    return acc\n",
                "def add(x, acc=None):\n    acc = [] if acc is None else acc\n    acc.append(x)\n    return acc\n"),
    "floateq": ("def done(p):\n    return p == 0.1\n", "import math\ndef done(p):\n    return math.isclose(p, 0.1)\n"),
    "fossil": ("def f():\n    # TODO: handle the empty case\n    return 1\n", "def f():\n    # handles the empty case below\n    return 1\n"),
    "ghost": ("def f():\n    # fixed in E9 (see errata)\n    return 1\n", "def f():\n    # fixed in E2 (see errata)\n    return 1\n"),
}


EXPECT = {"liar": 2}          # planted faults per bad snippet (1 unless listed): liar plants an is_ AND a get_ liar


def _selftest() -> bool:
    ok_all = True
    root = Path(tempfile.mkdtemp(prefix="kaleido_"))
    (root / "errata.md").write_text("# errata\n- E1 [TRUST] a\n- E2 [CRASH] b\n", encoding="utf-8")
    for lens, (bad, good) in PLANTS.items():
        for kind, code in (("bad", bad), ("good", good)):
            d = root / f"{lens}_{kind}"
            d.mkdir()
            (d / "mod.py").write_text(code, encoding="utf-8")
        nb = len(look([root / f"{lens}_bad"], [lens], refs=str(root)))
        ng = len(look([root / f"{lens}_good"], [lens], refs=str(root)))
        ok = nb == EXPECT.get(lens, 1) and ng == 0          # the exact count: every planted fault must be seen
        ok_all &= ok
        print(f"{'PASS' if ok else 'FAIL'} {lens}: fires on the planted bad snippet ({nb}) and is silent on its twin ({ng})")
    missing = set(LENSES) - set(PLANTS)
    print(f"{'PASS' if not missing else 'FAIL'} every lens has a planted pair (missing: {sorted(missing) or 'none'})")
    ok_all &= not missing
    g = root / "clamp_guarded"
    g.mkdir()
    (g / "mod.py").write_text("from bisect import bisect_left\nimport random\ndef pick(ts, t, rng):\n"
                              "    if not ts[0] <= t <= ts[-1]:\n        return rng.randrange(len(ts))\n"
                              "    return min(bisect_left(ts, t), len(ts) - 1)\n", encoding="utf-8")
    n = len(look([g], ["clamp"]))
    ok = n == 0
    ok_all &= ok
    print(f"{'PASS' if ok else 'FAIL'} clamp: a clamp behind a ts[0] <= t <= ts[-1] guard is not flagged ({n})")
    t = root / "twins_tested"
    (t / "tests").mkdir(parents=True)
    (t / "codec.py").write_text("def encode_row(r):\n    return str(r)\ndef decode_row(s):\n    return s\n", encoding="utf-8")
    (t / "tests" / "test_codec.py").write_text("def test_rt():\n    assert decode_row(encode_row(1)) == '1'\n", encoding="utf-8")
    n = len(look([t], ["twins"]))
    ok = n == 0
    ok_all &= ok
    print(f"{'PASS' if ok else 'FAIL'} twins: a round-trip test silences the pair ({n})")
    return ok_all


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    if "--list" in argv:
        for k, f in LENSES.items():
            print(f"{k:8s} {(f.__doc__ or '').split(':')[0].strip()}")
        return 0
    lenses = None
    if "--lens" in argv:
        lenses = argv[argv.index("--lens") + 1].split(",")
        unknown = [x for x in lenses if x not in LENSES]
        if unknown:
            print(f"unknown lens(es): {unknown}; --list shows them")
            return 2
    refs = argv[argv.index("--refs") + 1] if "--refs" in argv else None
    cap = int(argv[argv.index("--max") + 1]) if "--max" in argv else 15
    skip = {"--lens", "--refs", "--max"}
    paths = [Path(a) for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in skip)]
    if not paths:
        print(__doc__)
        return 2
    found = look(paths, lenses, refs)
    if "--json" in argv:
        print(json.dumps([asdict(f) for f in found], indent=1))
        return 0
    by: dict[str, list[Finding]] = {}
    for f in found:
        by.setdefault(f.lens, []).append(f)
    for lens in LENSES:
        items = by.get(lens, [])
        if lenses and lens not in lenses:
            continue
        print(f"== {lens}: {len(items)}")
        for f in items[:cap]:
            print(f"   {f.path}:{f.line}  {f.what}")
        if len(items) > cap:
            print(f"   ... {len(items) - cap} more (--max N or --json)")
    print(f"total: {len(found)} places to look across {len(by)} lens(es)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
