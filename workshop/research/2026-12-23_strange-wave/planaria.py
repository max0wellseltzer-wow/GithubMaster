"""planaria.py: cut a piece out and see how much of it the rest could grow back (regeneration, from the primordial soup plan).

A flatworm cut in half grows both halves again, because every part holds the plan of the whole. For each piece: take it out,
then look for each of its functions in all that is left (other pieces, the kits, the front commands, the workshop). A function is
the same when its code is, names and words aside. What is found would grow back; the rest lived only there.

    python -B planaria.py               the pieces that hold the most knowledge found nowhere else, and those that hold none
    python -B planaria.py NAME          one piece, function by function, and where each one lives on
    python -B planaria.py --selftest

Functions under 4 statements are not counted, nor are selftests, main and installers. It sees copied code, not the same idea
written differently: a piece that grows back at 0% may still have a twin (see tree.py). Reads files only.
"""
from __future__ import annotations

import ast
import hashlib
import sys
import warnings
from collections import defaultdict

from ghosts import ROOT, git

PLAIN = {"main", "selftest"}


def shape(node: ast.FunctionDef) -> str:
    """The function with every name of its own and every text blanked: what it does, not what it calls things."""
    own = {a.arg for a in ast.walk(node) if isinstance(a, ast.arg)} | {
        n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    seen: dict[str, str] = {}
    out = []
    for n in ast.walk(node):
        bit = type(n).__name__
        if isinstance(n, (ast.Name, ast.arg)):
            name = n.id if isinstance(n, ast.Name) else n.arg
            bit += seen.setdefault(name, f"v{len(seen)}") if name in own else name
        elif isinstance(n, ast.Attribute):
            bit += n.attr
        elif isinstance(n, ast.Constant):
            bit += type(n.value).__name__ if isinstance(n.value, str) else repr(n.value)
        out.append(bit)
    return hashlib.sha256(" ".join(out).encode()).hexdigest()[:16]


def functions(source: str) -> list[tuple[str, str, int]]:
    """[(name, shape, statements)] of a script's functions worth counting."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []
    out = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name not in PLAIN and not n.name.startswith("test"):
            if n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
                n.body = n.body[1:]
            size = sum(isinstance(x, ast.stmt) for x in ast.walk(n)) - 1
            if size >= 4:
                out.append((n.name, shape(n), size))
    return out


def owner(path: str) -> str:
    bits = path.split("/")
    return bits[-2] if bits[0] == "loadout" and len(bits) > 3 and "." in bits[-2] else ""


def grow(files: dict[str, str]) -> dict[str, list[tuple[str, int, list[str]]]]:
    """{piece: [(function, its size, where else it lives)]}."""
    homes, mine = defaultdict(set), defaultdict(list)
    for path, source in files.items():
        for name, what, size in functions(source):
            homes[what].add(path)
            if owner(path):
                mine[owner(path)].append((name, what, size))
    return {p: [(n, size, sorted(h for h in homes[what] if owner(h) != p)) for n, what, size in rows] for p, rows in mine.items()}


def share(rows: list[tuple[str, int, list[str]]]) -> float:
    return sum(s for _, s, back in rows if back) / sum(s for _, s, _ in rows)


def body() -> dict[str, list[tuple[str, int, list[str]]]]:
    skip = ("/evals/", "archive", "/install.py", ".claude/", "memory/", "workshop/research/", "plugins/", "/test_")
    paths = [p for p in git("ls-files", "*.py").decode().splitlines() if not any(s in f"/{p}" for s in skip)]
    return grow({p: (ROOT / p).read_text(encoding="utf-8", errors="replace") for p in paths if (ROOT / p).is_file()})


def summary() -> dict:
    got = body()
    rows = sorted(((round(share(r), 3), sum(s for _, s, back in r if not back), p) for p, r in got.items()))
    total, back = sum(s for r in got.values() for _, s, _ in r), sum(s for r in got.values() for _, s, b in r if b)
    return {"pieces": len(rows), "back": back / total, "none": sum(r[0] == 0 for r in rows), "whole": [r[2] for r in rows if r[0] == 1],
            "heavy": [[p, lost, s] for s, lost, p in sorted(rows, key=lambda r: -r[1])[:12]], "most": [[p, s] for s, _, p in rows[::-1][:12]]}


def selftest() -> int:
    one = 'def a(x):\n    """Say."""\n    y = x + 1\n    if y:\n        y = "p"\n    return y\n'
    two = 'def b(q):\n    z = q + 1\n    if z:\n        z = "other"\n    return z\n'
    assert functions(one)[0][1] == functions(two)[0][1] and functions(one)[0][1] != functions(two.replace("+", "-"))[0][1]
    got = grow({"loadout/kits/f/f.one/a.py": one, "loadout/kits/f/f.two/b.py": two + two.replace("def b", "def c").replace("1", "2")})
    assert share(got["f.one"]) == 1.0 and share(got["f.two"]) == 0.5 and got["f.one"][0][2] == ["loadout/kits/f/f.two/b.py"], got
    print("PLANARIA OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) > 1 or argv and argv[0].startswith("-"):
        print(__doc__)
        return 2
    if argv:
        rows = body().get(argv[0])
        if not rows:
            print(f"no piece {argv[0]} with functions to count")
            return 1
        print(f"{argv[0]}: {share(rows):.0%} would grow back")
        for name, size, back in rows:
            print(f"  {name:24} {size:3} statements  {'lives on in ' + ', '.join(back[:3]) if back else 'only here'}")
        return 0
    got = summary()
    print(f"{got['pieces']} pieces; {got['back']:.0%} of their code would grow back; {got['none']} pieces would leave nothing behind")
    print("the most lost with it: " + ", ".join(f"{p} ({n} statements)" for p, n, _ in got["heavy"][:8]))
    print("grows back best: " + ", ".join(f"{p} {s:.0%}" for p, s in got["most"][:8]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
