"""expect_audit.py - find test expectations nobody derived: magic numbers with no hand line, and asserts that
compare a thing with itself.

    python expect_audit.py PATH [PATH ...] [--json]      # test files only (test_*.py, *_test.py, tests/)
    python expect_audit.py --selftest

Rules:
  X-MAGIC      an expected value that is a bare literal - a float that is not round (1.5 is round, 0.0153 is not)
               or a count >= 10 - in `assert ... == LIT`, `pytest.approx(LIT)`, `assertEqual(x, LIT)`,
               `assertAlmostEqual(x, LIT)`, with no derivation comment on that line or the two above
               (a comment holding a digit, an operator or the words hand/derive/oracle/because).
               tv-forge E3 expected +1.5 % where the rule measures LOG moves; E11 expected 80 RESOLVED where a
               window spans the fixture's calendar gap; E9 counted bar 4 where it is bar 3.
  X-TAUTOLOGY  `assert a == a` / `assert r.x == r.x`: the same CALL-FREE expression on both sides; it cannot fail.
               (`f(x) == f(x)` is a determinism test - it can fail - and is left alone.)
A finding asks for one comment line: how the number follows from the fixture, worked by hand.
"""
from __future__ import annotations

import ast
import json
import re
import sys
import tempfile
from pathlib import Path

DERIVED = re.compile(r"#.*(\d|[-+*/=x]|hand|deriv|oracle|because|by construction|so\b)", re.I)
ROUND_FLOATS = {0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 0.25, 0.75, 0.1, 0.2, 0.05, 0.01, 10.0, 100.0}


def _magic(node: ast.AST) -> str | None:
    v = None
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        v = node.value
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) \
            and isinstance(node.operand.value, (int, float)):
        v = -node.operand.value
    if v is None:
        return None
    if isinstance(v, float) and abs(v) not in ROUND_FLOATS and len(repr(abs(v)).rstrip("0").split(".")[-1]) >= 2:
        return repr(v)
    if isinstance(v, int) and abs(v) >= 10 and v not in (100, 1000, 10, 60, 24):
        return repr(v)
    return None


def _expected_nodes(n: ast.AST) -> list[ast.AST]:
    out = []
    if isinstance(n, ast.Assert) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1 \
            and isinstance(n.test.ops[0], ast.Eq):
        out += [n.test.left, n.test.comparators[0]]
    if isinstance(n, ast.Call):
        name = ast.unparse(n.func)
        if name.endswith("approx") and n.args:
            out.append(n.args[0])
        if re.search(r"assert(Equal|AlmostEqual)$", name) and len(n.args) >= 2:
            out += n.args[:2]
    expanded = []
    for x in out:
        if isinstance(x, ast.Call) and ast.unparse(x.func).endswith("approx") and x.args:
            expanded.append(x.args[0])
        else:
            expanded.append(x)
    return expanded


def audit_source(path: str, src: str) -> list[tuple[str, str, int, str]]:
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    lines = src.splitlines()
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Assert) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1 \
                and isinstance(n.test.ops[0], (ast.Eq, ast.Is)) \
                and ast.unparse(n.test.left) == ast.unparse(n.test.comparators[0]) \
                and not any(isinstance(c, ast.Call) for c in ast.walk(n.test.left)):
            out.append(("X-TAUTOLOGY", path, n.lineno, f"`{ast.unparse(n.test)[:60]}` compares an expression with "
                                                       "itself: it cannot fail"))
        for e in _expected_nodes(n):
            lit = _magic(e)
            if lit is None:
                continue
            ln = e.lineno
            context = lines[max(0, ln - 3):ln]
            if any(DERIVED.search(c) for c in context):
                continue
            out.append(("X-MAGIC", path, ln, f"expected {lit} with no derivation: add the hand line that gets it "
                                             "from the fixture (or compute it from an independent formula)"))
    return sorted(set(out), key=lambda f: (f[1], f[2]))


def _is_test(p: Path) -> bool:
    return p.name.startswith("test_") or p.name.endswith("_test.py") or "tests" in p.parts


def audit(paths: list[Path]) -> list[tuple[str, str, int, str]]:
    out = []
    for root in paths:
        for f in (sorted(root.rglob("*.py")) if root.is_dir() else [root]):
            if _is_test(f):
                out += audit_source(str(f), f.read_text(encoding="utf-8", errors="replace"))
    return out


# ----------------------------------------------------------------------------------------------------- selftest
PLANT = '''import pytest
def test_target_hit():
    assert move(bars) == pytest.approx(0.015)
def test_resolved_count():
    assert len(resolved(world)) == 80
def test_round_trip():
    result = parse(render(x))
    assert result == result
def test_unittest_style(self):
    self.assertAlmostEqual(score(rows), 0.4183)
def test_helper_call():
    assert_close(move(bars), pytest.approx(0.0153))
def helper():
    # 2 + 2 = 4, far from the asserts above
    return 4
'''
CLEAN = '''import math, pytest
def test_target_hit():
    # 1.5 sigma of 1 % on a LOG scale: log(1.015) = 0.014889
    assert move(bars) == pytest.approx(0.014889, abs=1e-6)
def test_resolved_count():
    # 81 windows, minus the one that spans the fixture's calendar gap
    assert len(resolved(world)) == 80
def test_target_formula():
    assert move(bars) == pytest.approx(math.log(1.015))
def test_round_trip():
    assert parse(render(x)) == x
    assert score(rows, seed=7) == score(rows, seed=7)        # determinism, not a tautology
def test_small():
    assert count(rows) == 3 and ratio(rows) == 0.5
    assert frac(rows) == 0.25
'''


def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    fp = audit_source("test_plant.py", PLANT)
    got = {(r, ln) for r, _, ln, _ in fp}
    check("X-MAGIC: approx(0.015) with no hand line (tv-forge E3)", ("X-MAGIC", 3) in got)
    check("X-MAGIC: a count of 80 with no derivation (tv-forge E11)", ("X-MAGIC", 5) in got)
    check("X-TAUTOLOGY: result == result", ("X-TAUTOLOGY", 8) in got)
    check("X-MAGIC: unittest assertAlmostEqual(x, 0.4183)", ("X-MAGIC", 10) in got)
    check("X-MAGIC: approx(0.0153) passed to a helper, outside any assert ==", ("X-MAGIC", 12) in got)
    check("exactly 5 findings on the plant", len(fp) == 5)
    fc = audit_source("test_clean.py", CLEAN)
    check("clean twins (hand lines, a formula, a real round trip, small/round numbers): 0 findings", fc == [])
    if fc:
        print("   ", fc)
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "lib.py").write_text(PLANT, encoding="utf-8")
        (Path(td) / "test_x.py").write_text(PLANT, encoding="utf-8")
        check("only test files are read", {Path(p).name for _, p, _, _ in audit([Path(td)])} == {"test_x.py"})
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    found = audit([Path(a) for a in argv if not a.startswith("--")])
    if "--json" in argv:
        print(json.dumps([dict(zip(("rule", "path", "line", "why"), f)) for f in found], indent=1))
    else:
        for r, p, ln, why in found:
            print(f"{r:12} {p}:{ln}  {why}")
        print(f"{len(found)} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
