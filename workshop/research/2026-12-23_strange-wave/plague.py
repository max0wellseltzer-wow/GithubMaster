"""plague.py: poison one shared function and see which pieces fall ill (epidemiology, from the discovery campaigns list).

Every piece borrows from the kit files in loadout/kits/*.py. A function there is patient zero; it infects each function that
calls it, and each piece that calls one of those. So the reach of a function is the number of pieces one bug in it can hurt.

    python -B plague.py               the functions with the longest reach
    python -B plague.py NAME          who catches it from NAME, and by which way in
    python -B plague.py --selftest

It has one real outbreak to be judged by: on 2026-12-24 a bug in `_substitutions` (supernova.py) made 11 pieces break. It reads calls
by name, so a function handed over in a variable is missed, and a call made only on a rare path counts like any other. Reads files only.
"""
from __future__ import annotations

import ast
import sys
import warnings
from collections import defaultdict

from ghosts import ROOT, git

OUTBREAK = ("_substitutions", ["cut.ask", "envdump.refuse", "guard.curlpipe", "guard.emptybody", "guard.forcepush", "guard.rmroot",
                               "guard.running", "guard.worktree", "mainpush.refuse", "paidfuse.fuse", "rtk.base"])


def names(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def borrows(tree: ast.AST, kits: set[str]) -> set[str]:
    """What the code takes from the kit files: kit.f under any name the file is imported by, and f from `from kit import f`."""
    nodes = list(ast.walk(tree))
    called = {a.asname or a.name for n in nodes if isinstance(n, ast.Import) for a in n.names if a.name in kits} | kits | {"kit"}   # kit = hookkit(), loaded late
    return {n.attr for n in nodes if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in called} | {
        a.name for n in nodes if isinstance(n, ast.ImportFrom) and n.module in kits for a in n.names}


def spread(kits: dict[str, str], pieces: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """{kit function: {piece it can hurt: the kit function that piece calls}}. pieces is {name: {path: source}}."""
    inside: dict[str, set[str]] = {}
    files_ = {p.rsplit("/", 1)[-1][:-3] for p in kits}
    for source in kits.values():
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and "selftest" not in node.name:
                inside.setdefault(node.name, set()).update(names(node))
    borrowed = defaultdict(set)                              # piece: kit functions it calls itself
    for piece, files in pieces.items():
        for source in files.values():
            borrowed[piece] |= borrows(ast.parse(source), files_) & inside.keys()
    callers = defaultdict(set)
    for f, calls in inside.items():
        for g in calls & inside.keys():
            callers[g].add(f)
    out = {}
    for zero in inside:
        ill, edge = {zero}, [zero]
        while edge:
            for f in callers[edge.pop()] - ill:
                ill.add(f)
                edge.append(f)
        out[zero] = {p: sorted(borrowed[p] & ill)[0] for p in sorted(borrowed) if borrowed[p] & ill}
    return out


def world() -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    kits, pieces = {}, defaultdict(dict)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for path in git("ls-files", "loadout/*.py").decode().splitlines():
            if "/evals/" in path or "archive" in path or path.endswith("/install.py") or not (ROOT / path).is_file():
                continue
            source, bits = (ROOT / path).read_text(encoding="utf-8", errors="replace"), path.split("/")
            try:
                ast.parse(source)
            except SyntaxError:
                continue
            if len(bits) == 3 and bits[1] == "kits":
                kits[path] = source
            elif len(bits) > 3 and "." in bits[-2] and bits[1] != "plugins":
                pieces[bits[-2]][path] = source
    return kits, pieces


def report() -> dict:
    kits, pieces = world()
    ill = spread(kits, pieces)
    zero, real = OUTBREAK
    order = sorted(pieces)
    top = sorted((f for f in ill if ill[f]), key=lambda f: (-len(ill[f]), f))
    keep = top[:40] + [zero] * (zero not in top[:40] and zero in ill)
    return {"pieces": order, "functions": len(ill), "safe": len(set(order) - {p for v in ill.values() for p in v}),
            "ill": {f: [order.index(p) for p in ill[f]] for f in keep}, "zero": zero, "said": len(ill.get(zero, {})),
            "real": real, "caught": sorted(set(real) & set(ill.get(zero, {}))), "missed": sorted(set(real) - set(ill.get(zero, {})))}


def selftest() -> int:
    kit = "def low(x):\n    return x\ndef mid(x):\n    return low(x)\ndef lone():\n    return 1\n"
    got = spread({"loadout/kits/hookkit.py": kit}, {"a.a": {"a.py": "import hookkit as kit\nkit.mid(1)\nx.lone()\n"}, "b.b": {"b.py": "from hookkit import low\nlow(1)\n"},
                                 "c.c": {"c.py": "def low(): pass\nlow()\n"}})
    assert got == {"low": {"a.a": "mid", "b.b": "low"}, "mid": {"a.a": "mid"}, "lone": {}}, got
    print("PLAGUE OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) > 1 or argv and argv[0].startswith("-"):
        print(__doc__)
        return 2
    if argv:
        ill = spread(*world()).get(argv[0])
        if ill is None:
            print(f"no kit function {argv[0]}")
            return 1
        print(f"{argv[0]} can hurt {len(ill)} pieces")
        for piece, way in ill.items():
            print(f"  {piece:28} by {way}")
        return 0
    got = report()
    print(f"{got['functions']} kit functions, {len(got['pieces'])} pieces; {got['safe']} pieces borrow nothing and are immune")
    for f, ill in list(got["ill"].items())[:12]:
        print(f"  {f:24} {len(ill):4} pieces")
    print(f"the real outbreak, {got['zero']}: said {got['said']}; of the {len(got['real'])} that broke it named {len(got['caught'])}; missed: {', '.join(got['missed']) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
