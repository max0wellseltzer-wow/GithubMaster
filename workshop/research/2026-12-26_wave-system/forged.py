"""forged.py: plant a fault in a guard; does its own selftest notice? (the Forged evidence wave)

A selftest that says OK over a broken guard is worse than none. So every guard and check is copied aside and broken a few
times, one small fault at a time, in the code that runs live (never in the selftest), and its selftest is run on each:

    and/or     one `and` becomes `or`, or back             compare   one == becomes !=, one < becomes >=, one `in` `not in`
    not        one `not` is dropped                        early     one `if` that returns early never does
    number     one number moves by one                     mute      the hook answers nothing at all

    python -B forged.py [WORD...]        pieces whose name holds a word (default: all guards and checks): faults noticed
    python -B forged.py --show WORD      the faults that went unnoticed, line by line
    python -B forged.py --selftest

A fault nobody notices is a place to look, not always a hole: some change nothing a hook can be asked about.
"""
from __future__ import annotations

import ast
import os
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EACH = 8                                    # faults planted per script, one of them always `mute` when there is a reply()
SWAP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.In: ast.NotIn,
        ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


def live(tree: ast.Module) -> list:
    """The nodes of the code that runs outside the selftest and the constants' docstrings."""
    out = []
    for top in tree.body:
        if isinstance(top, ast.FunctionDef) and "selftest" not in top.name and top.name != "main":
            out += [node for node in ast.walk(top) if node is not top]
    return out


def faults(source: str, seed: str, each: int = EACH) -> list[tuple[str, int, str]]:
    """[(kind, line, the source with that one fault)]."""
    def places(tree):
        for node in live(tree):
            if isinstance(node, ast.BoolOp):
                yield "and/or", node
            elif isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
                yield "compare", node
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
                yield "not", node
            elif isinstance(node, ast.If) and isinstance(node.body[0], (ast.Return, ast.Continue)):
                yield "early", node
            elif isinstance(node, ast.Constant) and type(node.value) is int and node.value > 1:
                yield "number", node

    count = len(list(places(ast.parse(source))))
    picked = sorted(random.Random(seed).sample(range(count), min(count, each - 1)))
    out = []
    for index in picked:
        tree = ast.parse(source)
        kind, node = list(places(tree))[index]
        if kind == "and/or":
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        elif kind == "compare":
            node.ops[0] = SWAP[type(node.ops[0])]()
        elif kind == "not":
            node.op, node.operand = ast.Not(), ast.UnaryOp(ast.Not(), node.operand)
        elif kind == "early":
            node.test = ast.Constant(False)
        else:
            node.value += 1
        out.append((kind, node.lineno, ast.unparse(ast.fix_missing_locations(tree))))
    tree = ast.parse(source)
    for top in tree.body:
        if isinstance(top, ast.FunctionDef) and top.name == "reply":
            top.body = [ast.Return(ast.Constant(None))]
            out.append(("mute", top.lineno, ast.unparse(ast.fix_missing_locations(tree))))
    return out


def passes(script: Path) -> bool:
    try:
        return subprocess.run([sys.executable, "-B", str(script), "--selftest"], capture_output=True, timeout=90, stdin=subprocess.DEVNULL).returncode == 0
    except subprocess.TimeoutExpired:
        return False                        # a fault that hangs the test is a fault noticed


def forge(script: Path, tree: Path) -> list[tuple[str, int, bool]] | None:
    """[(kind, line, noticed)] of one script, broken in the copy at `tree`; None when its selftest fails unbroken."""
    copy = tree / script.relative_to(ROOT)
    source = script.read_text(encoding="utf-8")
    if not passes(copy):
        return None
    out = []
    for kind, line, broken in faults(source, script.name):
        copy.write_text(broken, encoding="utf-8")
        out.append((kind, line, not passes(copy)))
    copy.write_text(source, encoding="utf-8")
    return out


def scripts(words: list[str]) -> list[Path]:
    found = [p for kind in ("guards", "checks") for p in (ROOT / "loadout" / kind).rglob("*.py")]
    return sorted(p for p in found if p.name != "install.py" and "archived" not in p.parts and any(w in p.parent.name for w in words or [""])
                  and all(w in p.read_text(encoding="utf-8", errors="replace") for w in ("def selftest(", "def reply(")))


def selftest() -> int:
    source = "def reply(ev):\n    if not ev:\n        return None\n    return 1 if ev['n'] > 3 and ev['x'] in 'ab' else None\n\n\ndef selftest():\n    assert 1 == 1\n"
    planted = faults(source, "x")
    kinds = {kind for kind, _, _ in planted}
    assert {"mute", "not", "early", "compare", "and/or"} <= kinds | {"number"} and len(planted) > 4, kinds
    assert all("assert 1 == 1" in text and text != ast.unparse(ast.parse(source)) for _, _, text in planted)
    print("FORGED OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    show = "--show" in argv
    homes = scripts([a for a in argv if not a.startswith("-")])
    with tempfile.TemporaryDirectory(prefix="forged", ignore_cleanup_errors=True) as tmp:
        for name in ("loadout", "config", ".claude"):
            shutil.copytree(ROOT / name, Path(tmp) / name, symlinks=True, ignore=shutil.ignore_patterns("skills", "archived", "__pycache__", "experiments"))
        with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            got = dict(zip(homes, pool.map(lambda s: forge(s, Path(tmp)), homes)))
    done = {s: r for s, r in got.items() if r}
    for script, rows in sorted(done.items(), key=lambda kv: sum(n for _, _, n in kv[1]) / len(kv[1])):
        missed = [(kind, line) for kind, line, noticed in rows if not noticed]
        print(f"{len(rows) - len(missed)}/{len(rows)}  {script.parent.name:22} {', '.join(f'{k} {n}' for k, n in missed)}")
        for kind, line in missed if show else []:
            print(f"        {line:4} {kind:8} {script.read_text(encoding='utf-8').splitlines()[line - 1].strip()[:150]}")
    rows = [r for rs in done.values() for r in rs]
    print(f"{sum(n for _, _, n in rows)} of {len(rows)} faults noticed, in {len(done)} scripts; mute: {sum(n for k, _, n in rows if k == 'mute')} of "
          f"{sum(k == 'mute' for k, _, _ in rows)}; not tried, selftest fails in the copy: {', '.join(s.parent.name for s, r in got.items() if r is None) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
