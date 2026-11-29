"""One table for every number that decides a verdict. Read-only on the code it reads (AST only, never imports it).

  python goalposts.py survey PATH... [--top N] [--json]     # where the policy numbers live; duplicates, conflicts
  python goalposts.py version TABLE.py|TABLE.json           # gates/<sha256[:12]> of the values
  python goalposts.py check PATH... --table T [--allow ALLOW.txt] [--strict]
  python goalposts.py --selftest

A policy literal is: a float in a comparison (`p <= 0.05`); an int other than 0, 1, -1 compared directly
(`n > 30`); a number multiplying a cost (`2 * cost`); a default, keyword argument or assignment whose name looks like
policy (alpha, threshold, cutoff, level, power, min_*, max_*, *_reps, reps, nulls, n_null*, *_alpha, *_threshold,
*_target). Cost arithmetic with no number (`x - cost`) is listed as a FORM: the rule is in the code, not the table.
TABLE: a .py with a dict literal named TABLE (or ENTRIES = {key: (value, meaning)}), or a .json dict
({key: value} or {key: {"value": v}}). The version is "gates/" + sha256(json.dumps(values, sort_keys=True))[:12],
the same formula as tv-tests harness/gates_table.py, so a changed number is a new version without anyone bumping it.
ALLOW.txt: one line per allowed literal, `GLOB VALUE REASON...`; a line without a reason is refused.
check exits 1 on any literal whose value is not in the table (and, with --strict, on copies of table values).
"""
from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

POLICY_NAME = re.compile(r"(?i)^(alpha|threshold|thresh|cutoff|level|power|reps|nulls|n_nulls?|n_null_\w*|min_\w+|"
                         r"max_\w+|\w+_reps|\w+_alpha|\w+_threshold|\w+_cutoff|\w+_target|\w+_nulls?|null_\w+)$")
SKIP_INT = {0, 1, -1}


def _num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        v = _num(node.operand)
        return None if v is None else -v
    return None


def _name(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def literals(path: Path) -> list[dict]:
    """Every policy-shaped number (and cost FORM) in one file: {file, line, kind, name, value}."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError) as e:
        return [{"file": str(path), "line": getattr(e, "lineno", 0) or 0, "kind": "UNPARSED", "name": "",
                 "value": None}]
    out, seen = [], set()

    def add(node, kind, name, value):
        key = (node.lineno, getattr(node, "col_offset", 0), kind)
        if key not in seen:
            seen.add(key)
            out.append({"file": str(path), "line": node.lineno, "kind": kind, "name": name, "value": value})

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            sides = [node.left, *node.comparators]
            label = next((_name(s) for s in sides if _name(s)), "")
            for s in sides:
                v = _num(s)
                if v is None:
                    continue
                if isinstance(v, float) or v not in SKIP_INT:
                    add(s, "compare", label, v)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Sub, ast.Add, ast.Div)):
            for side, other in ((node.left, node.right), (node.right, node.left)):
                if "cost" in _name(other).lower():
                    v = _num(side)
                    if v is not None and isinstance(node.op, ast.Mult) and v not in SKIP_INT:
                        add(side, "cost-mult", _name(other), v)
                    elif v is None and _name(side) and isinstance(node.op, (ast.Sub, ast.Add)):
                        add(node, "cost-form", f"{_name(node.left)} {type(node.op).__name__} {_name(node.right)}",
                            None)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            a = node.args
            pos = a.posonlyargs + a.args
            for arg, d in list(zip(pos[len(pos) - len(a.defaults):], a.defaults)) + \
                    [(k, d) for k, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]:
                v = _num(d)
                if v is not None and POLICY_NAME.match(arg.arg):
                    add(d, "default", arg.arg, v)
        elif isinstance(node, ast.Call):
            for kw in node.keywords:
                v = _num(kw.value)
                if kw.arg and v is not None and POLICY_NAME.match(kw.arg):
                    add(kw.value, "kwarg", kw.arg, v)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            v = _num(node.value) if node.value is not None else None
            for t in targets:
                n = _name(t)
                if v is not None and n and POLICY_NAME.match(n):
                    add(node.value, "assign", n, v)
    return sorted(out, key=lambda r: r["line"])


def py_files(paths) -> list[Path]:
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            out += [f for f in sorted(p.rglob("*.py")) if "__pycache__" not in f.parts]
        elif p.suffix == ".py":
            out.append(p)
    return out


def survey(paths) -> dict:
    rows = [r for f in py_files(paths) for r in literals(f)]
    by_value: dict = {}
    by_name: dict = {}
    for r in rows:
        if r["value"] is not None:
            by_value.setdefault(r["value"], []).append(r)
        if r["name"] and r["kind"] in ("default", "kwarg", "assign"):
            by_name.setdefault(r["name"].lower(), []).append(r)
    conflicts = {n: rs for n, rs in by_name.items() if len({r["value"] for r in rs}) > 1}
    dups = {n: rs for n, rs in by_name.items() if n not in conflicts and len({r["file"] for r in rs}) > 1}
    return {"rows": rows, "by_value": by_value, "conflicts": conflicts, "duplicates": dups}


def survey_lines(s: dict, top: int = 15, base: Path | None = None) -> list[str]:
    def short(r):
        f = Path(r["file"])
        try:
            f = f.relative_to(base) if base else Path(f.name)
        except ValueError:
            pass
        return f"{f.as_posix()}:{r['line']}"
    rows = s["rows"]
    files = {r["file"] for r in rows}
    out = [f"SURVEY {len(rows)} policy-shaped literal(s) in {len(files)} file(s); "
           f"{len(s['conflicts'])} name conflict(s), {len(s['duplicates'])} duplicated name(s)"]
    for n, rs in sorted(s["conflicts"].items()):
        groups: dict = {}
        for r in rs:
            groups.setdefault(r["value"], []).append(r)
        out.append(f"CONFLICT {n}: " + " | ".join(
            f"{v!r} x{len(g)} ({short(g[0])}{' ...' if len(g) > 1 else ''})"
            for v, g in sorted(groups.items(), key=lambda kv: -len(kv[1]))))
    for n, rs in sorted(s["duplicates"].items()):
        out.append(f"DUPLICATE {n}={rs[0]['value']!r} in {len({r['file'] for r in rs})} files: "
                   + ", ".join(short(r) for r in rs[:6]))
    multi = sorted(((v, rs) for v, rs in s["by_value"].items() if len({r['file'] for r in rs}) > 1),
                   key=lambda kv: -len({r["file"] for r in kv[1]}))
    for v, rs in multi[:top]:
        out.append(f"VALUE {v!r:<8} {len(rs):3} use(s) in {len({r['file'] for r in rs}):2} files: "
                   + ", ".join(f"{short(r)}({r['kind']})" for r in rs[:4]) + (" ..." if len(rs) > 4 else ""))
    forms = [r for r in rows if r["kind"] == "cost-form"]
    for r in forms[:5]:
        out.append(f"FORM {short(r)} {r['name']} (cost arithmetic in code, not a table entry)")
    return out


def table_values(path: Path) -> dict:
    if path.suffix == ".json":
        d = json.loads(path.read_text(encoding="utf-8-sig"))
        return {k: (v["value"] if isinstance(v, dict) and "value" in v else v) for k, v in d.items()}
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    found = {}
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) \
            else []
        for t in targets:
            if isinstance(t, ast.Name) and t.id in ("TABLE", "ENTRIES") and node.value is not None:
                try:
                    found[t.id] = ast.literal_eval(node.value)
                except ValueError:
                    pass
    if "TABLE" in found:
        return dict(found["TABLE"])
    if "ENTRIES" in found:
        return {k: (v[0] if isinstance(v, (tuple, list)) else v) for k, v in found["ENTRIES"].items()}
    raise ValueError(f"{path}: no literal TABLE or ENTRIES dict")


def version_of(values: dict) -> str:
    return "gates/" + hashlib.sha256(json.dumps(values, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def load_allow(path: Path | None) -> list[tuple[str, float, str]]:
    out = []
    if not path:
        return out
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split(None, 2)
        if len(parts) < 3 or not parts[2].strip():
            raise ValueError(f"{path.name}:{n}: allow line needs GLOB VALUE REASON (a reason is required)")
        out.append((parts[0], float(parts[1]), parts[2].strip()))
    return out


def check(paths, table: Path, allow: Path | None = None, strict: bool = False) -> tuple[list[str], int]:
    values = table_values(table)
    tv = {float(v) for v in values.values() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    rules = load_allow(allow)
    lines, bad = [f"TABLE {version_of(values)} ({len(values)} entries) from {table.name}"], 0
    for f in py_files(paths):
        if f.resolve() == table.resolve():
            continue
        for r in literals(f):
            if r["value"] is None:
                continue
            rel = Path(r["file"]).as_posix()
            why = next((reason for g, v, reason in rules if float(r["value"]) == v and
                        (fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(Path(rel).name, g))), None)
            where = f"{Path(r['file']).name}:{r['line']} {r['kind']} {r['name']} {r['value']!r}"
            if why:
                lines.append(f"ALLOWED  {where}  ({why})")
            elif float(r["value"]) in tv:
                lines.append(f"COPY     {where}  (equals a table value: read it from the table)")
                bad += strict
            else:
                lines.append(f"INLINE   {where}  (not in the table)")
                bad += 1
    lines.append(f"{'FAIL' if bad else 'OK'}: {bad} literal(s) fail")
    return lines, bad


# ---- selftest --------------------------------------------------------------------------------------------------
def _selftest() -> bool:
    ok = True

    def t(label, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + label)
        ok &= bool(cond)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d = Path(td)
        (d / "table.py").write_text(
            'ENTRIES = {"confirm.alpha": (0.05, "level"), "confirm.null_strategies": (1000, "nulls"),\n'
            '           "confirm.cost_multiplier": (2, "2x cost"), "impostors.mcs_alpha": (0.10, "MCS")}\n',
            encoding="utf-8")
        (d / "gate.py").write_text(
            "def judge(p, n, cost, x, alpha=0.05):\n"
            "    second = 2 * cost\n"
            "    net = x - cost\n"
            "    return p <= alpha and n > 1000 and net > 0\n", encoding="utf-8")
        (d / "court.py").write_text("def mcs(losses, alpha=0.10):\n    return alpha\n", encoding="utf-8")
        allow = d / "allow.txt"
        allow.write_text("court.py 0.10 Hansen-Lunde-Nason MCS convention, deliberately not the CONFIRM alpha\n",
                         encoding="utf-8")
        lines, bad = check([d], d / "table.py", allow)
        t("clean tree passes check (copies and allowlist only)", bad == 0)
        t("allowlisted impostors alpha shows ALLOWED with reason", any("ALLOWED" in l and "Hansen" in l for l in lines))
        t("2 * cost is found as cost-mult", any(r["kind"] == "cost-mult" and r["value"] == 2
                                                for r in literals(d / "gate.py")))
        t("x - cost is listed as a FORM", any(r["kind"] == "cost-form" for r in literals(d / "gate.py")))
        t("--strict fails on copies", check([d], d / "table.py", allow, strict=True)[1] > 0)
        (d / "gate.py").write_text((d / "gate.py").read_text(encoding="utf-8").replace("p <= alpha", "p <= 0.2"),
                                   encoding="utf-8")                       # planted: an inline goalpost
        lines, bad = check([d], d / "table.py", allow)
        t("planted inline 0.2 fails check", bad == 1 and any("INLINE" in l and "0.2" in l for l in lines))
        try:
            allow.write_text("court.py 0.10\n", encoding="utf-8")
            check([d], d / "table.py", allow)
            t("allow line without a reason is refused", False)
        except ValueError:
            t("allow line without a reason is refused", True)
        v1 = version_of(table_values(d / "table.py"))
        t("version matches harness formula", v1 == "gates/" + hashlib.sha256(json.dumps(
            {"confirm.alpha": 0.05, "confirm.null_strategies": 1000, "confirm.cost_multiplier": 2,
             "impostors.mcs_alpha": 0.10}, sort_keys=True).encode()).hexdigest()[:12])
        (d / "t.json").write_text(json.dumps({"confirm.alpha": {"value": 0.10}}), encoding="utf-8")
        t("json table reads and a changed value changes version",
          version_of(table_values(d / "t.json")) != version_of({"confirm.alpha": 0.05}))
        (d / "other.py").write_text("def f(alpha=0.01):\n    pass\n", encoding="utf-8")
        s = survey([d])
        t("survey flags alpha conflict across files", "alpha" in s["conflicts"]
          and {r["value"] for r in s["conflicts"]["alpha"]} == {0.05, 0.10, 0.01})
        (d / "other.py").write_text("def f(alpha=0.05):\n    pass\n", encoding="utf-8")
        (d / "court.py").write_text("def g(min_trades=30):\n    pass\n", encoding="utf-8")
        (d / "c2.py").write_text("def h(min_trades=30):\n    pass\n", encoding="utf-8")
        s = survey([d])
        t("survey flags duplicated min_trades", "min_trades" in s["duplicates"])
        (d / "broken.py").write_text("def (:\n", encoding="utf-8")
        t("unparsable file is reported, not a crash", any(r["kind"] == "UNPARSED" for r in survey([d])["rows"]))
    print("SELFTEST", "PASSED" if ok else "FAILED")
    return ok


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    flags = {"--top", "--table", "--allow"}
    pos = [a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and argv[i - 1] not in flags]
    if argv[0] == "survey":
        s = survey(pos)
        if "--json" in argv:
            print(json.dumps({k: s[k] for k in ("rows", "conflicts", "duplicates")}, indent=1, default=str))
        else:
            base = Path(pos[0]) if len(pos) == 1 and Path(pos[0]).is_dir() else None
            print("\n".join(survey_lines(s, int(opt("--top", 15)), base)))
        return 0
    if argv[0] == "version":
        vals = table_values(Path(pos[0]))
        print(version_of(vals), f"({len(vals)} entries)")
        return 0
    if argv[0] == "check":
        try:
            lines, bad = check(pos, Path(opt("--table")), Path(opt("--allow")) if opt("--allow") else None,
                               "--strict" in argv)
        except ValueError as e:
            print("REFUSED:", e)
            return 2
        print("\n".join(lines))
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
