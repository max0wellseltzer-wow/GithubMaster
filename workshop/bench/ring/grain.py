"""grain: what a file's functions were really handed while the file's own selftest ran, and which of them only compute.

A function that only computes can be asked anything a thousand times a second, so it is the ground the ring works on.
`pure_in` finds them by reading (no clock, no disk, no network, no name it does not know); `harvest` runs the selftest in
this process and writes down the plain arguments each was called with. Run it in a child: a selftest may end the process."""
from __future__ import annotations

import ast
import contextlib
import io
import os
import runpy
import sys
import threading

SAFE = set("""len str int float bool list tuple set dict frozenset sorted reversed min max sum any all abs round range enumerate zip map filter isinstance
 repr ord chr divmod pow bytes hash type iter next slice format hex bin callable getattr hasattr ValueError TypeError KeyError IndexError Exception
 StopIteration UnicodeDecodeError OverflowError RecursionError SyntaxError AttributeError ZeroDivisionError LookupError""".split())
MODS = set("""re json math html string shlex collections itertools textwrap fnmatch functools operator statistics bisect heapq difflib ast posixpath
 ntpath unicodedata base64 urllib""".split())
TOUCHES = set("""read_text write_text read_bytes write_bytes exists is_file is_dir iterdir glob rglob stat unlink mkdir resolve cwd home now today time
 environ stdin stdout open urlopen system popen getenv shuffle random""".split())


def free(fn: ast.FunctionDef):
    """(names it reads and does not bind or None when it does more than compute, attributes it reads)."""
    bound, read, attrs = set(), set(), set()
    if fn.decorator_list:
        return None, attrs
    for n in ast.walk(fn):
        if isinstance(n, (ast.Global, ast.Nonlocal, ast.Yield, ast.YieldFrom, ast.Await, ast.Import, ast.ImportFrom)):
            return None, attrs
        if isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, ast.Name):
            (read if isinstance(n.ctx, ast.Load) else bound).add(n.id)
        elif isinstance(n, ast.Attribute):
            attrs.add(n.attr)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n is not fn:
            bound.add(n.name)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
    return read - bound, attrs


def pure_in(tree: ast.Module) -> dict:
    """{name: node} of the top level functions that only compute, and call only such functions."""
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    known = {t.id for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))
             for top in (n.targets if isinstance(n, ast.Assign) else [n.target]) for t in ast.walk(top) if isinstance(t, ast.Name)}
    known |= {(a.asname or a.name).split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names} & MODS
    known |= {a.asname or a.name for n in tree.body if isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] in MODS for a in n.names}
    need = {}
    for name, fn in funcs.items():
        reads, attrs = free(fn)
        a = fn.args
        if reads is not None and not attrs & TOUCHES and name != "selftest" and not (a.vararg or a.kwarg or a.kwonlyargs):
            need[name] = reads - SAFE - known
    while True:
        drop = [name for name, reads in need.items() if not reads <= set(need)]
        if not drop:
            return {name: funcs[name] for name in need}
        for name in drop:
            del need[name]


def plain(v, room=None) -> bool:
    """A value that can be written down and read back: no object, no file, not too big."""
    room = room if room is not None else [3000]
    room[0] -= 1
    if room[0] < 0:
        return False
    if v is None or type(v) in (bool, int, float):
        return True
    if type(v) is str:
        room[0] -= len(v) // 8
        return room[0] >= 0
    if type(v) in (list, tuple, set, frozenset):
        return all(plain(x, room) for x in v)
    return type(v) is dict and all(plain(k, room) and plain(x, room) for k, x in v.items())


def harvest(path: str, most: int = 60) -> dict:
    """{function: [its arguments as text, ...]} from one run of `path --selftest` in this process."""
    path = os.path.abspath(path)
    with open(path, encoding="utf-8") as f:
        pure = pure_in(ast.parse(f.read()))
    first, got = {fn.lineno: name for name, fn in pure.items()}, {name: {} for name in pure}

    def tap(frame, event, arg):
        if event == "call" and frame.f_code.co_filename == path:
            name = first.get(frame.f_code.co_firstlineno)
            if name and frame.f_code.co_name == name and len(got[name]) < most:
                a = pure[name].args
                args = tuple(frame.f_locals.get(x.arg) for x in a.posonlyargs + a.args)
                if plain(args):
                    got[name].setdefault(repr(args), None)
    sys.argv = [path, "--selftest"]
    sys.path.insert(0, os.path.dirname(path))
    threading.setprofile(tap)
    sys.setprofile(tap)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            runpy.run_path(path, run_name="__main__")
    except (SystemExit, Exception):  # noqa: BLE001  (a red selftest still says what its functions were handed)
        pass
    finally:
        sys.setprofile(None)
        threading.setprofile(None)
    return {name: list(calls) for name, calls in got.items() if calls}
