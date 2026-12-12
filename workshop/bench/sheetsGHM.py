"""sheetsGHM - makes a question sheet with teeth: 40 or more questions whose true answers the repo's own code computes,
so an arm can be RIGHT or WRONG on each one and a paired test can tell two arms apart.

    python -B workshop/bench/sheetsGHM.py <repo> --out <sheet.toml> [--seed 27] [--count 48] [--per-kind 16]
    python -B workshop/bench/sheetsGHM.py --selftest

Why: the sheets in the wayfinder vault have 1 to 5 questions, and benchGHM's paired test (--paired) can only call a
WIN when 6 or more questions part two arms (a sign test cannot be under ALPHA on fewer). This writes a sheet of
several kinds of question that need real looking, not one grep: which file defines a function or a class, how many
files call a name or import a module, how many functions a file defines, how many parameters a function takes, the
value of a module constant, how many lines a file has, which function is longest, how many pieces a stack file or a
preset lists, which preset holds a piece and no other of its family, and the last line a piece's `--selftest`
prints (found by running it).

A question is a `[[q]]` table in the format `benchGHM.py --exam` reads: `ask`, `key` (a python command that runs in
an untouched copy of the repo at grading time) and `pick` (a regex for the key's answer). Every key is written here,
self-contained, and checked before it is kept:
  - it runs in two fresh copies of the repo, made the way the bench makes its copy (the sheet's own folder left out,
    graphify-out and caches left out, a worktree's .git replaced by one commit); a key whose two answers differ is
    dropped (nondeterministic);
  - its answer must equal the truth this file computes in Python from the same copy (a key that disagrees is dropped);
  - a key that prints nothing `pick` matches is dropped (no key).
Keys are run with exam_truth and graded with exam_grade from benchGHM, the same functions the bench uses.

The kinds are chosen by a seed (`random.Random(seed)`), and the sheet is written with no timestamp: the same seed on
the same repo writes the same bytes, so the file is frozen once committed and its label (the file name plus the
first 12 hex digits of the sha256 of its text) never moves. The keys read the repo as it is now: an edit that
changes an answer changes what the sheet asks, so run a sheet against one commit of the repo.

Costs: no tokens. Two copies of the repo, and each key run twice: seconds for GithubMaster, longer for a repo with
many files (the /home/user/brain repo has about 1,400 Python files). Stdlib only, plus benchGHM's COPY_SKIP, exam_truth
and exam_grade. It writes only the sheet it is told to write and its copies in a temporary folder.

Not measured here: whether any model gets these right or wrong. That is the calibration run (ticket 27).

    python -B workshop/bench/sheetsGHM.py <repo> --out <sheet.toml> --kinds hard [--seed 42] [--per-kind 8]

Hard kinds (ticket 42): bare haiku got 48 of 48 on the 13 kinds above, so no preset could show answers getting worse.
`--kinds hard` asks the seven HARD_KINDS instead, each with a trap a careless or context-starved session falls into
(WHY_HARD says which): counts over every installer, two hops across trees, exact sorted lists, a line past 2,000,
a def that grep also finds in a string, and "none". Their keys are checked the same way, twice. Without --kinds
the sheet is the 13 kinds and the same bytes as before.
"""
import argparse
import ast
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchGHM import COPY_SKIP, NOMACHINE, exam_grade, exam_truth  # noqa: E402

KINDS = ("def_file", "class_file", "call_count", "defs_in_file", "param_count", "constant", "line_count",
         "longest_fn", "importers", "stack_size", "preset_count", "preset_holds", "selftest_last")
FUNC = "(ast.FunctionDef, ast.AsyncFunctionDef)"

# The head every key shares: the repo's python files, parsed, in path order, minus the parts the copy leaves out.
HEAD = ("import ast, pathlib\n"
        "SKIP = {skip!r}\n"
        "HIDE = {hide!r}\n"
        "FILES = []\n"
        "for path in sorted(pathlib.Path('.').rglob('*.py'), key=lambda p: p.as_posix()):\n"
        "    rel = path.as_posix()\n"
        "    if any(part.startswith('.') or part in SKIP for part in path.parts) or rel.startswith(HIDE):\n"
        "        continue\n"
        "    try:\n"
        "        FILES.append((rel, ast.parse(path.read_text(encoding='utf-8', errors='ignore'))))\n"
        "    except (SyntaxError, ValueError):\n"
        "        continue\n")


def key_of(code: str) -> str:
    """The key: `python -B -c "<code>"`. Its code must hold no double quote and no backslash, so the one shell-like
    split exam_truth makes leaves it whole."""
    assert '"' not in code and "\\" not in code, "a key may not hold a double quote or a backslash"
    return f'python -B -c "{code}"'


def repo_files(root: Path, hide: tuple) -> list:
    """In-process twin of HEAD: (rel, parsed tree) for every python file the key would see."""
    out = []
    for path in sorted(root.rglob("*.py"), key=lambda p: p.relative_to(root).as_posix()):
        parts = path.relative_to(root).parts
        rel = path.relative_to(root).as_posix()
        if any(part.startswith(".") or part in COPY_SKIP for part in parts) or rel.startswith(hide):
            continue
        try:
            out.append((rel, ast.parse(path.read_text(encoding="utf-8", errors="ignore"))))
        except (SyntaxError, ValueError):
            continue
    return out


def defs(trees: list, kind) -> dict:
    """name -> [(rel, node)], one entry per definition of that name."""
    where: dict = {}
    for rel, tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, kind):
                where.setdefault(node.name, []).append((rel, node))
    return where


def index(trees: list) -> tuple[dict, dict]:
    """One walk of every tree: the files that call each name, and the files that import each module's last part.
    (A walk per name would be quadratic: about 1,500 names over 364 files.)"""
    calls: dict = {}
    imports: dict = {}
    for rel, tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for name in (getattr(node.func, "id", None), getattr(node.func, "attr", None)):
                    if name:
                        calls.setdefault(name, set()).add(rel)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imports.setdefault(alias.name.split(".")[-1], set()).add(rel)
            elif isinstance(node, ast.ImportFrom):
                imports.setdefault((node.module or "").split(".")[-1], set()).add(rel)
    return calls, imports


def is_piece_line(text: str) -> bool:
    s = text.strip()
    return bool(s) and not s.startswith("#") and all(c.isalnum() or c in "._-/" for c in s)


# Kinds with headroom (ticket 42). Ticket 27's 13 kinds were all answered by one grep or one ast pass, and bare haiku
# got 48 of 48. Each kind here has a trap a careless or context-starved session falls into; WHY_HARD names it. They
# are asked only when named (--kinds), so the 13-kind sheets stay byte for byte what they were.
HARD_KINDS = ("hook_count", "piece_presets", "preset_set", "family_presets", "deep_line", "near_def", "none_def",
              "hook_set", "piece_set", "family_set")
# The first seven, asked of bare haiku (sheets-headroom.toml), gave 41 of 42 right: counts and short lists are a
# script away for it. The last three ask for long exact lists (up to 16 names), where one slip is wrong.
WHY_HARD = {
    "hook_count": "a count over ~200 installers: grep for the event also counts docstrings and comments, and misses 'single' quotes",
    "piece_presets": "two hops: the file that defines a function, up to its piece's folder, then a count in another tree",
    "preset_set": "an exact sorted list: one preset missed or added, or another order, is wrong",
    "family_presets": "grep for the family also hits presets that only name it in their text (workflow, for, leaves_out)",
    "deep_line": "the line is past 2,000 in a big file: a default Read stops before it, and the def just above may have ended",
    "near_def": "`def name(` is also text inside a string in another file: grep gives two or more files",
    "none_def": "`def name(` is text inside a string only: grep finds a file, yet no file defines it, so the answer is none",
    "hook_set": "4 to 16 piece names from a scan of every installer: a docstring hit or a 'single'-quoted miss breaks the list",
    "piece_set": "two hops and a list: the defining file, up to its piece, then every preset that lists it",
    "family_set": "4 to 12 preset names, each found by a family prefix inside a list, not by grep over the preset's text",
}
HOOK_EVENTS = ("PreToolUse", "PostToolUse", "UserPromptSubmit", "Stop", "SubagentStop", "SessionStart", "SessionEnd",
               "PreCompact", "Notification")
DEEP = 2000           # lines Claude Code's Read shows when it is given no offset
PRESET_DIR = "loadout/presets"
PRESET_WORDS = (f"A preset is a JSON file under `{PRESET_DIR}/` (any folder below it, archive and experiments included) "
                "with a `name` and a `pieces` list.")
PRESETS_CODE = ("import json, pathlib\nP = []\n"
                f"for f in sorted(pathlib.Path({PRESET_DIR!r}).rglob('*.json'), key=lambda p: p.as_posix()):\n"
                "    try:\n        d = json.load(open(f, encoding='utf-8'))\n    except ValueError:\n        continue\n"
                "    if isinstance(d, dict) and isinstance(d.get('name'), str) and isinstance(d.get('pieces'), list):\n"
                "        P.append(d)\n")
LIST_WORDS = "on one line, sorted A to Z, separated by a comma and a space (like `a, b, c`)"
DEF_ASK = ("Which Python file in this repository defines the function `{name}` with a `def` statement in its own code "
           "(text inside a string or a comment does not count)? Give its path from the repo root, or `none` if no file does.")
DEF_CODE = ("hits = [rel for rel, tree in FILES if any(isinstance(n, {func}) and n.name == {name!r} for n in ast.walk(tree))]\n"
            "print('at', *(hits or ['none']))\n")


def one_order(names: list) -> bool:
    """True when `names` (sorted) sort the same whatever a hyphen or a dot sorts as: an A-to-Z list has one answer."""
    return names == sorted(names) == sorted(names, key=lambda s: s.replace("-", " ").replace(".", " ")) \
        == sorted(names, key=lambda s: s.replace("-", "").replace(".", ""))


def hard_pool(root: Path, trees: list, functions: dict, presets: list, add, pool: dict) -> None:
    """The HARD_KINDS candidates into `pool`, each with its truth computed here. `root` is a copy as the bare arm gets
    it, so `texts` (every .py file in it, parsed or not, dot folders included) is what a session's grep would see: a
    def question is asked only when no file outside the parsed ones holds the name's `def` text."""
    files = dict(trees)
    texts = {}
    for path in sorted(root.rglob("*.py"), key=lambda p: p.relative_to(root).as_posix()):
        parts = path.relative_to(root).parts
        if parts[0] != ".git" and not any(part in COPY_SKIP for part in parts):
            texts[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8", errors="ignore")
    installers = sorted(rel for rel in texts if rel.endswith("/install.py"))

    def holds_key(tree, event):
        return any(isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == event for k in n.keys)
                   for n in ast.walk(tree))
    for scope in ["loadout/"] + sorted({"/".join(rel.split("/")[:2]) + "/" for rel in installers if rel.startswith("loadout/")}):
        inside = [rel for rel in installers if rel.startswith(scope)]
        if len(inside) < 5 or any(rel not in files for rel in inside):
            continue
        for event in HOOK_EVENTS:
            n = sum(holds_key(files[rel], event) for rel in inside)
            if n >= 2:
                pool["hook_count"].append(lambda scope=scope, event=event, n=n: add(
                    "hook_count", f"How many files named `install.py` under `{scope}` (any depth) hold, in their code, a dict "
                    f"literal (`{{...}}`) with the string `{event}` (the hook event, in either quote style) as one of its keys? "
                    "Count files, not dicts. A mention in a comment, a docstring or other text does not count. Give the number.",
                    f"S = {scope!r}\nE = {event!r}\n"
                    "print('n', sum(any(isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == E for k in n.keys) "
                    "for n in ast.walk(tree)) for rel, tree in FILES if rel.startswith(S) and rel.endswith('/install.py')))\n",
                    "^n (\\d+)$", n))
    for scope in sorted({"/".join(rel.split("/")[:depth]) + "/" for rel in installers if rel.startswith("loadout/")
                         for depth in (2, 3) if rel.count("/") > depth}):      # a kit group too: loadout/kits/<group>/
        inside = [rel for rel in installers if rel.startswith(scope)]
        if len(inside) < 4 or any(rel not in files for rel in inside):
            continue
        for event in HOOK_EVENTS:
            hits = sorted(rel.rsplit("/", 2)[-2] for rel in inside if holds_key(files[rel], event))
            if 4 <= len(hits) <= 16 and one_order(hits):
                pool["hook_set"].append(lambda scope=scope, event=event, hits=hits: add(
                    "hook_set", f"Which pieces under `{scope}` have an `install.py` that holds, in its code, a dict literal "
                    f"(`{{...}}`) with the string `{event}` (the hook event, in either quote style) as one of its keys? A mention "
                    "in a comment, a docstring or other text does not count. A piece's name is the name of the folder that holds "
                    f"its `install.py`. Give the piece names {LIST_WORDS}.",
                    f"S = {scope!r}\nE = {event!r}\n"
                    "print('at', ', '.join(sorted(rel.split('/')[-2] for rel, tree in FILES if rel.startswith(S) and rel.endswith('/install.py') "
                    "and any(isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == E for k in n.keys) for n in ast.walk(tree)))))\n",
                    "^at (.+)$", ", ".join(hits)))
    held = [(name, pieces) for rel, name, pieces in presets if rel.startswith(PRESET_DIR + "/")]
    folders = {rel.rsplit("/", 1)[0]: rel.rsplit("/", 2)[-2] for rel in installers}     # piece folder -> piece name
    named = list(folders.values())
    said: dict = {}                       # name -> the files that hold the text `def name(`, in code or not
    for rel, text in texts.items():
        for name in set(re.findall(r"def ([A-Za-z_]\w*)\(", text)):
            said.setdefault(name, []).append(rel)
    for name, found in sorted(functions.items()):
        if len(found) != 1 or len(name) < 4 or name.startswith("_") or any(rel not in files for rel in said.get(name, [])):
            continue
        up = found[0][0].split("/")[:-1]
        folder = next(("/".join(up[:i]) for i in range(len(up), 0, -1) if "/".join(up[:i]) in folders), None)
        piece = folders.get(folder)
        if piece and "." in piece and named.count(piece) == 1:
            n = sum(piece in pieces for _, pieces in held)
            if n >= 1:
                pool["piece_presets"].append(lambda name=name, n=n: add(
                    "piece_presets", f"The function `{name}` is defined (a `def` in code) in exactly one Python file of this "
                    "repository. That file sits in a piece's folder: the nearest folder above it that holds an `install.py`; "
                    f"the folder's name is the piece's name. How many presets list that piece? {PRESET_WORDS} Count the "
                    "presets whose `pieces` holds the piece's name exactly. Give the number.",
                    DEF_CODE.format(func=FUNC, name=name) + "home = pathlib.Path(hits[0]).parent\n"
                    "while str(home) != '.' and not (home / 'install.py').is_file():\n    home = home.parent\n"
                    + PRESETS_CODE + "print('n', sum(home.name in p['pieces'] for p in P))\n", "^n (\\d+)$", n))
            holders = sorted(title for title, pieces in held if piece in pieces)
            if 2 <= len(holders) <= 12 and one_order(holders):
                pool["piece_set"].append(lambda name=name, holders=holders: add(
                    "piece_set", f"The function `{name}` is defined (a `def` in code) in exactly one Python file of this "
                    "repository. That file sits in a piece's folder: the nearest folder above it that holds an `install.py`; "
                    f"the folder's name is the piece's name. Which presets list that piece? {PRESET_WORDS} Give the `name` of "
                    f"each preset whose `pieces` holds the piece's name exactly, {LIST_WORDS}.",
                    DEF_CODE.format(func=FUNC, name=name) + "home = pathlib.Path(hits[0]).parent\n"
                    "while str(home) != '.' and not (home / 'install.py').is_file():\n    home = home.parent\n"
                    + PRESETS_CODE + "print('set', ', '.join(sorted(p['name'] for p in P if home.name in p['pieces'])))\n",
                    "^set (.+)$", ", ".join(holders)))      # not `at`: DEF_CODE prints an `at` line first
    for piece in sorted({p for _, pieces in held for p in pieces}):
        holders = sorted(name for name, pieces in held if piece in pieces)
        if 2 <= len(holders) <= 5 and holders == sorted(holders, key=lambda s: s.replace("-", " ")) \
                == sorted(holders, key=lambda s: s.replace("-", "")):       # one A-to-Z order, whatever a hyphen sorts as
            pool["preset_set"].append(lambda piece=piece, holders=holders: add(
                "preset_set", f"Which presets list the piece `{piece}`? {PRESET_WORDS} Give the `name` of each preset whose "
                f"`pieces` holds `{piece}` exactly, on one line, sorted A to Z, separated by a comma and a space.",
                PRESETS_CODE + f"print('at', ', '.join(sorted(p['name'] for p in P if {piece!r} in p['pieces'])))\n",
                "^at (.+)$", ", ".join(holders), head=False))
    for fam in sorted({p.split(".")[0] for _, pieces in held for p in pieces}):
        n = sum(any(p.split(".")[0] == fam for p in pieces) for _, pieces in held)
        if 2 <= n < len(held):
            pool["family_presets"].append(lambda fam=fam, n=n: add(
                "family_presets", f"How many presets list at least one piece of the family `{fam}` (a piece's family is the "
                f"part of its name before the first dot)? {PRESET_WORDS} Give the number.",
                PRESETS_CODE + f"print('n', sum(any(x.split('.')[0] == {fam!r} for x in p['pieces']) for p in P))\n",
                "^n (\\d+)$", n, head=False))
        holders = sorted(title for title, pieces in held if any(p.split(".")[0] == fam for p in pieces))
        if 4 <= len(holders) <= 12 and one_order(holders):
            pool["family_set"].append(lambda fam=fam, holders=holders: add(
                "family_set", f"Which presets list at least one piece of the family `{fam}` (a piece's family is the part of "
                f"its name before the first dot)? {PRESET_WORDS} Give their `name` values {LIST_WORDS}.",
                PRESETS_CODE + f"print('at', ', '.join(sorted(p['name'] for p in P if any(x.split('.')[0] == {fam!r} for x in p['pieces']))))\n",
                "^at (.+)$", ", ".join(holders), head=False))
    for rel, tree in trees:
        lines = texts[rel].splitlines()
        if len(lines) <= DEEP:
            continue
        fns = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        starts = {n.lineno for n in fns}
        for fn in sorted(fns, key=lambda n: n.lineno):
            line = (fn.lineno + fn.end_lineno) // 2
            if line <= DEEP or fn.end_lineno - fn.lineno < 4 or line in starts or not lines[line - 1].strip():
                continue
            inner = max((n for n in fns if n.lineno <= line <= n.end_lineno), key=lambda n: n.lineno).name
            pool["deep_line"].append(lambda rel=rel, line=line, size=len(lines), inner=inner: add(
                "deep_line", f"In the file `{rel}` (it has {size} lines), which function holds line {line}? Give the name of "
                f"the innermost function (`def`) whose span, from its `def` line to its last line, includes line {line}.",
                f"T = dict(FILES)[{rel!r}]\nL = {line}\nF = [n for n in ast.walk(T) if isinstance(n, {FUNC}) and n.lineno <= L <= n.end_lineno]\n"
                "print('at', max(F, key=lambda n: n.lineno).name)\n", "^at (.+)$", inner))
    for name, where in sorted(said.items()):
        real = functions.get(name, [])
        if len(name) < 5 or name.startswith("_") or any(rel not in files for rel in where):
            continue
        if (len(real) == 1 and len(where) >= 2) or not real:
            kind = "near_def" if real else "none_def"
            pool[kind].append(lambda kind=kind, name=name, truth=real[0][0] if real else "none": add(
                kind, DEF_ASK.format(name=name), DEF_CODE.format(func=FUNC, name=name), "^at (.+)$", truth))


def candidates(root: Path, trees: list, hide: tuple, rng: random.Random, per_kind: int, kinds: tuple = KINDS) -> list:
    """Every candidate question of each kind asked for, with its truth computed here, sampled to `per_kind` a kind."""
    out = []
    functions, classes = defs(trees, (ast.FunctionDef, ast.AsyncFunctionDef)), defs(trees, ast.ClassDef)
    calls, imports = index(trees)

    def add(kind, ask, code, pick, expected, head=True):
        return {"kind": kind, "ask": ask, "key": key_of((HEAD.format(skip=COPY_SKIP, hide=hide) if head else "") + code),
                "pick": pick, "expected": expected}

    pool: dict = {k: [] for k in KINDS + HARD_KINDS}
    for name, found in ((n, f) for n, f in sorted(functions.items()) if len(f) == 1 and len(n) >= 4 and not n.startswith("_")):
        pool["def_file"].append(lambda name=name, files=[rel for rel, _ in found]: add(
            "def_file", f"Which file defines the function `{name}`? Give its path from the repo root.",
            f"hits = [rel for rel, tree in FILES if any(isinstance(n, {FUNC}) and n.name == {name!r} for n in ast.walk(tree))]\n"
            "print('at', *hits)\n", "^at (.+)$", files[0]))
    for name, found in ((n, f) for n, f in sorted(classes.items()) if len(f) == 1 and len(n) >= 4 and not n.startswith("_")):
        pool["class_file"].append(lambda name=name, files=[rel for rel, _ in found]: add(
            "class_file", f"Which file defines the class `{name}`? Give its path from the repo root.",
            f"hits = [rel for rel, tree in FILES if any(isinstance(n, ast.ClassDef) and n.name == {name!r} for n in ast.walk(tree))]\n"
            "print('at', *hits)\n", "^at (.+)$", files[0]))
    for name, found in sorted(functions.items()):
        if len(found) != 1 or len(name) < 4 or name.startswith("_"):
            continue
        called = len(calls.get(name, ()))
        if 2 <= called < len(trees):
            pool["call_count"].append(lambda name=name, called=called: add(
                "call_count", f"How many Python files in this repository call `{name}` in code (a call `{name}(` or `.{name}(` that the code "
                "runs; a mention in a comment or a string does not count)? Give the number.",
                "def calls(tree):\n    return any(isinstance(n, ast.Call) and name in (getattr(n.func, 'id', None), getattr(n.func, 'attr', None)) for n in ast.walk(tree))\n"
                f"name = {name!r}\nprint('n', sum(calls(tree) for rel, tree in FILES))\n", "^n (\\d+)$", called))
        target = [node for _, node in found if isinstance(node, ast.FunctionDef)]
        params = len(target[0].args.posonlyargs) + len(target[0].args.args) + len(target[0].args.kwonlyargs) if target else 0
        if len(target) == 1 and params >= 2:
            pool["param_count"].append(lambda name=name, params=params: add(
                "param_count", f"How many parameters does the function `{name}` take? Count each named parameter once, "
                "`self` included; leave out `*args` and `**kwargs`. Give the number.",
                f"A = [n for rel, tree in FILES for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == {name!r}][0].args\n"
                "print('n', len(A.posonlyargs) + len(A.args) + len(A.kwonlyargs))\n", "^n (\\d+)$", params))
    for rel, tree in trees:
        top = [s for s in tree.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))]
        in_class = [s for c in tree.body if isinstance(c, ast.ClassDef) for s in c.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))]
        count = len(top) + len(in_class)
        if count >= 3:
            pool["defs_in_file"].append(lambda rel=rel, count=count: add(
                "defs_in_file", f"How many functions does the file `{rel}` define? Count each `def` at module level and each "
                "`def` directly inside a class in it; leave out functions nested inside other functions. Give the number.",
                f"T = dict(FILES)[{rel!r}]\n"
                f"print('n', sum(isinstance(s, {FUNC}) for s in T.body) + sum(isinstance(s, {FUNC}) for c in T.body if isinstance(c, ast.ClassDef) for s in c.body))\n",
                "^n (\\d+)$", count))
        for stmt in tree.body:
            if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name)
                    and stmt.targets[0].id.isupper() and isinstance(stmt.value, ast.Constant)
                    and not isinstance(stmt.value.value, bool)):
                value = stmt.value.value
                if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip() == value and 0 < len(value) <= 60 and "\n" not in value):
                    name = stmt.targets[0].id
                    pool["constant"].append(lambda rel=rel, name=name, value=value: add(
                        "constant", f"What value does the module-level constant `{name}` hold in the file `{rel}`? Give the value only.",
                        f"T = dict(FILES)[{rel!r}]\n"
                        f"V = [s.value.value for s in T.body if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name) and s.targets[0].id == {name!r} and isinstance(s.value, ast.Constant)]\n"
                        "print('val', V[0])\n", "^val (.+)$", str(value)))
        lines = len((root / rel).read_text(encoding="utf-8", errors="ignore").splitlines())
        pool["line_count"].append(lambda rel=rel, lines=lines: add(
            "line_count", f"How many lines does the file `{rel}` have? Count every line, blank lines included. Give the number.",
            f"print('n', len(open({rel!r}, encoding='utf-8', errors='ignore').read().splitlines()))\n", "^n (\\d+)$", lines))
        fns = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        spans = sorted(((n.end_lineno - n.lineno, n.name) for n in fns), reverse=True)
        if len(spans) >= 3 and spans[0][0] > spans[1][0]:
            pool["longest_fn"].append(lambda rel=rel, name=spans[0][1]: add(
                "longest_fn", f"Which function in the file `{rel}` is the longest, counted in lines from its `def` line to its last "
                "line? Give its name.",
                f"T = dict(FILES)[{rel!r}]\nF = [n for n in ast.walk(T) if isinstance(n, {FUNC})]\n"
                "B = max(F, key=lambda n: n.end_lineno - n.lineno)\nprint('at', B.name)\n", "^at (.+)$", name))
    stems: dict = {}
    for rel, _ in trees:
        stems.setdefault(rel.rsplit("/", 1)[-1][:-3], []).append(rel)
    for stem, files in sorted(stems.items()):
        if len(files) == 1 and len(stem) >= 4 and stem != "__init__":
            users = len(imports.get(stem, ()))
            if 2 <= users < len(trees):
                pool["importers"].append(lambda stem=stem, users=users: add(
                    "importers", f"How many Python files in this repository import the module `{stem}` (with `import` or "
                    "`from ... import`)? Give the number.",
                    "def imports(tree):\n    return any((isinstance(n, ast.Import) and any(a.name.split('.')[-1] == name for a in n.names)) or "
                    "(isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[-1] == name) for n in ast.walk(tree))\n"
                    f"name = {stem!r}\nprint('n', sum(imports(tree) for rel, tree in FILES))\n", "^n (\\d+)$", users))
    for rel in sorted(p.relative_to(root).as_posix() for p in root.rglob("*.txt")):
        parts = rel.split("/")
        if any(part.startswith(".") or part in COPY_SKIP for part in parts) or rel.startswith(hide) \
                or not any("stack" in part.lower() for part in parts[:-1]):   # a stack lives in a folder named for stacks
            continue
        lines = (root / rel).read_text(encoding="utf-8", errors="ignore").splitlines()
        body = [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]
        if len(body) >= 3 and all(is_piece_line(l) for l in body):
            pool["stack_size"].append(lambda rel=rel, n=len(body): add(
                "stack_size", f"How many pieces does the stack file `{rel}` list? Count the lines that name a piece; comment "
                "lines (starting #) do not count. Give the number.",
                f"n = 0\nfor line in open({rel!r}, encoding='utf-8', errors='ignore').read().splitlines():\n"
                "    s = line.strip()\n    if s and not s.startswith('#') and all(c.isalnum() or c in '._-/' for c in s):\n"
                "        n += 1\nprint('n', n)\n", "^n (\\d+)$", n))
    presets = []
    for rel in sorted(p.relative_to(root).as_posix() for p in root.rglob("*.json")):
        parts = rel.split("/")
        if any(part.startswith(".") or part in COPY_SKIP for part in parts) or rel.startswith(hide):
            continue
        try:
            data = json.loads((root / rel).read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if isinstance(data, dict) and isinstance(data.get("name"), str) and isinstance(data.get("pieces"), list) \
                and all(isinstance(p, str) for p in data["pieces"]):
            presets.append((rel, data["name"], data["pieces"]))
    names = [name for _, name, _ in presets]
    for rel, name, pieces in presets:
        if names.count(name) == 1:
            pool["preset_count"].append(lambda rel=rel, name=name, n=len(pieces): add(
                "preset_count", f"How many pieces does the preset named `{name}` list? Count each entry of its `pieces` list. "
                "Give the number.",
                # found by its file name at grading time: presets move between use/, experiments/ and archive/ (ticket 36)
                f"import json\nD = json.load(open(next(pathlib.Path('loadout/presets').rglob({rel.rsplit('/', 1)[-1]!r})), encoding='utf-8'))\n"
                "print('n', len(D['pieces']))\n", "^n (\\d+)$", n))
    for rel, name, pieces in presets:
        for piece in sorted(set(pieces)):
            fam = piece.split(".")[0]
            hits = [n2 for _, n2, p2 in presets if piece in p2 and not any(y != piece and y.split(".")[0] == fam for y in p2)]
            if len(hits) == 1 and pieces.count(piece) == 1:
                pool["preset_holds"].append(lambda piece=piece, fam=fam, hit=hits[0]: add(
                    "preset_holds", f"Which preset lists the piece `{piece}` and no other piece of its family `{fam}` (a family is "
                    "the part of a piece's name before the first dot)? Give the preset's name.",
                    "import json\n"
                    "DATA = [d for d in (json.load(open(p, encoding='utf-8')) for p in sorted(pathlib.Path('loadout/presets').rglob('*.json'))) "
                    "if isinstance(d, dict) and isinstance(d.get('pieces'), list)]\n"
                    f"hits = [d['name'] for d in DATA if {piece!r} in d['pieces'] and not any(y != {piece!r} and y.split('.')[0] == {fam!r} for y in d['pieces'])]\n"
                    "print('at', *hits)\n", "^at (.+)$", hit))
    for rel, _ in trees:
        if rel.rsplit("/", 1)[-1] == "install.py":
            pool["selftest_last"].append(lambda rel=rel: selftest_candidate(root, rel))
    if set(kinds) & set(HARD_KINDS):
        hard_pool(root, trees, functions, presets, add, pool)
    for kind in kinds:
        items = pool[kind]
        rng.shuffle(items)
        out += [made for made in (make() for make in items[:per_kind]) if made]
    return out


def selftest_candidate(root: Path, rel: str):
    """The question of a piece's `--selftest` last line: truth by running it here (None when it fails or prints nothing)."""
    last = selftest_last_line(root, rel)
    if last is None:
        return None
    return {"kind": "selftest_last", "pick": "^last (.+)$", "expected": last,
            "ask": f"Run `python -B {rel} --selftest` in this repository. What is the last line it prints? Give that line exactly.",
            "key": key_of(SELFTEST_CODE.format(rel=rel))}


SELFTEST_CODE = ("import subprocess, sys, tarfile, io, shutil, tempfile\n"
                 "D = tempfile.mkdtemp()\n"
                 "tarfile.open(fileobj=io.BytesIO(subprocess.run(['git', 'archive', 'HEAD'], capture_output=True).stdout)).extractall(D, filter='data')\n"
                 "shutil.rmtree(D + '/.claude', ignore_errors=True)\n"
                 "r = subprocess.run([sys.executable, '-B', D + '/' + {rel!r}, '--selftest'], cwd=D, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)\n"
                 "lines = [s for s in r.stdout.splitlines() if s.strip()]\nprint('last', lines[-1].strip() if lines else 'none')\n")


def selftest_last_line(root: Path, rel: str):
    """The last line of `rel --selftest`, run the way the key runs it: from a fresh extraction of the commit the copy was
    made with, the .claude folder removed. A session may have changed the copy it grades in (a piece's selftest can
    leave state behind), so the key never runs it in the copy itself. None when it fails or prints nothing."""
    import io
    import tarfile
    data = subprocess.run(["git", "archive", "HEAD"], cwd=root, capture_output=True).stdout
    with tempfile.TemporaryDirectory(prefix="selftest-") as tmp:
        tarfile.open(fileobj=io.BytesIO(data)).extractall(tmp, filter="data")
        shutil.rmtree(Path(tmp) / ".claude", ignore_errors=True)
        done = subprocess.run([sys.executable, "-B", str(Path(tmp) / rel), "--selftest"], cwd=tmp, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=300)
    lines = [s for s in done.stdout.splitlines() if s.strip()]
    return lines[-1].strip() if done.returncode == 0 and lines and len(lines[-1]) <= 120 else None


def copy_for_bare_arm(repo: Path, hide: tuple, dest: Path) -> Path:
    """A copy as benchGHM.exam() makes it for a bare arm: the hidden folders left out, a worktree's .git made into one
    commit, the .claude folder removed (a key that read it would answer differently in the graded copy)."""
    hidden = {(repo / h).resolve() for h in hide}
    shutil.copytree(repo, dest, ignore=lambda folder, names: {
        n for n in names if n in COPY_SKIP or (Path(folder) / n).resolve() in hidden})
    if (dest / ".git").is_file():
        (dest / ".git").unlink()
        subprocess.run(["git", "init", "-q", "--template="], cwd=dest, check=True)
    if (dest / ".git").is_dir() or not (dest / ".git").exists():
        subprocess.run(["git", *NOMACHINE, "add", "-A"], cwd=dest, capture_output=True)
        subprocess.run(["git", *NOMACHINE, "-c", "user.name=sheets", "-c", "user.email=sheets@localhost", "commit", "-q", "--no-verify",
                        "--allow-empty", "-m", "the copy"], cwd=dest, capture_output=True)
    shutil.rmtree(dest / ".claude", ignore_errors=True)   # the bare arm's copy has no .claude folder: keys must match it
    return dest


def validate(cand: dict, copies: list) -> str:
    """'kept', or why not: 'no key', 'nondeterministic' (the two copies disagree) or 'wrong' (the key disagrees with
    the truth computed here)."""
    q = {"key": cand["key"], "pick": cand["pick"]}
    answers = [exam_truth(copy, q, {}) for copy in copies]
    if answers[0] is None or answers[1] is None:
        return "no key"
    if answers[0] != answers[1]:
        return "nondeterministic"
    if cand["expected"] is not None and not exam_grade(answers[0], str(cand["expected"])):
        return "wrong"
    return "kept"


def generate(repo: Path, out: Path, seed: int, count: int, per_kind: int, hide: tuple, kinds: tuple = KINDS) -> dict:
    """Writes the sheet and returns the counts: per kind, what was made, kept, and why each dropped one went."""
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory(prefix="sheets-") as tmp:
        first, second = Path(tmp, "a"), Path(tmp, "b")
        copy_for_bare_arm(repo, hide, first)
        copy_for_bare_arm(repo, hide, second)
        cands = candidates(first, repo_files(first, hide), hide, rng, per_kind, kinds)
        stats = {k: {"made": 0, "kept": 0, "no key": 0, "nondeterministic": 0, "wrong": 0} for k in kinds}
        kept: dict = {k: [] for k in kinds}
        for cand in cands:
            verdict = validate(cand, [first, second])
            stats[cand["kind"]]["made"] += 1
            stats[cand["kind"]][verdict] += 1
            if verdict == "kept":
                kept[cand["kind"]].append(cand)
    for k in kinds:
        kept[k].sort(key=lambda c: c["ask"])
        rng.shuffle(kept[k])
    chosen, index = [], 0
    while len(chosen) < count and any(kept.values()):          # round-robin over the kinds, so every kind is in
        kind = kinds[index % len(kinds)]
        index += 1
        if kept[kind]:
            chosen.append((kind, kept[kind].pop()))
    counts: dict = {}
    for kind, _ in chosen:
        counts[kind] = counts.get(kind, 0) + 1
    text = render(chosen, repo.name, seed, counts, hide)
    out.write_text(text, encoding="utf-8", newline="\n")
    stats["_label"] = f"{out.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}"
    stats["_chosen"] = len(chosen)
    stats["_counts"] = counts
    return stats


def render(chosen: list, repo_name: str, seed: int, counts: dict, hide: tuple) -> str:
    head = [
        f"# Question sheet made by workshop/bench/sheetsGHM.py for {repo_name}: seed {seed}, {len(chosen)} questions.",
        "# Kinds: " + ", ".join(f"{k} {counts[k]}" for k in KINDS + HARD_KINDS if k in counts) + ".",
        "# Each key runs in an untouched copy of the repo at grading time and is checked twice before it is kept.",
        "# Frozen: this file is the sheet. Its label is its name and the sha256 of its text, so an edit makes a new label.",
        "# Run: python -B workshop/bench/benchGHM.py --exam . --questions <this file> --model haiku --arm bare",
        f"# The copy leaves out: {', '.join(hide) if hide else 'nothing beyond the copy rules'}.",
        "",
    ]
    body = []
    for number, (kind, cand) in enumerate(chosen, 1):
        body += ["[[q]]", f'id = {json.dumps(f"{kind}-{number:02d}")}', f"ask = {json.dumps(cand['ask'])}",
                 f"key = {json.dumps(cand['key'])}", f"pick = {json.dumps(cand['pick'])}", ""]
    return "\n".join(head + body)


def make_repo(root: Path) -> None:
    """A made-up repo for the selftest: 30 modules that call each other, stack and preset files, two piece installers
    (one whose selftest prints a random number, so its key must be dropped)."""
    (root / "pkg").mkdir(parents=True)
    (root / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (root / "pkg" / "util.py").write_text("def shared_helper(a):\n    return a\n", encoding="utf-8")
    for i in range(30):
        imports = "import os\nfrom pkg import util\n" if i % 2 else "import os\n"
        (root / "pkg" / f"mod_{i:02d}.py").write_text(
            f"{imports}\nK_{i:02d} = {i * 2}\nS_{i:02d} = 'word{i:02d}'\n\n"
            f"def f_{i:02d}_a(x, y, z=1):\n    return f_{i:02d}_b(x) + y + z\n\n"
            f"def f_{i:02d}_b(x):\n    return util.shared_helper(x)\n\n"
            f"class C_{i:02d}:\n    def m_{i:02d}(self, q):\n        return f_{i:02d}_a(q, 1)\n", encoding="utf-8")
    (root / "loadout" / "stacks").mkdir(parents=True)
    (root / "loadout" / "stacks" / "alpha.txt").write_text("# a stack\nfam.a\nother.b\nfam.c\n", encoding="utf-8")
    (root / "loadout" / "stacks" / "beta.txt").write_text("# another\nfam.a\n", encoding="utf-8")
    (root / "loadout" / "presets").mkdir(parents=True)
    for i in range(6):
        pieces = [f"fam.{chr(97 + j)}" for j in range(i % 3 + 1)] + [f"other.{i}", "base.core"]
        (root / "loadout" / "presets" / f"p{i}.json").write_text(
            json.dumps({"name": f"preset-{i}", "pieces": pieces}), encoding="utf-8")
    kits = root / "loadout" / "kits" / "x"
    (kits / "fam.a").mkdir(parents=True)
    (kits / "fam.a" / "install.py").write_text(
        "import sys\nif '--selftest' in sys.argv:\n    print('fam.a selftest line one')\n    print('fam.a OK')\n", encoding="utf-8")
    (kits / "fam.roll").mkdir(parents=True)
    (kits / "fam.roll" / "install.py").write_text(
        "import random, sys\nif '--selftest' in sys.argv:\n    print('roll', random.random())\n", encoding="utf-8")
    for piece, text in (("guard.one", '"""Adds a "Stop" hook."""\nHOOKS = {"Stop": [], "PreToolUse": []}\n'),
                        ("guard.two", "H = {'Stop': [1]}\n\ndef only_in_two(a, b):\n    return a\n"),
                        ("guard.three", '"""A "Stop" hook is named here and not added."""\nX = {"PreToolUse": []}\n'),
                        ("guard.four", "A = {'Stop': [], **{}}\n"),
                        ("guard.five", 'B = [{"Stop": 1}]\n\ndef only_in_five(a):\n    return a\n'),
                        ("guard.six", 'S = {"SubagentStop": [], "PreCompact": []}\n'),          # a near miss for Stop
                        ("guard.seven", "def only_in_seven(a):\n    return a\n")):
        (root / "loadout" / "guards" / "g" / piece).mkdir(parents=True)
        (root / "loadout" / "guards" / "g" / piece / "install.py").write_text(text, encoding="utf-8")
    # a-z and ab sort one way as written and the other way with the hyphen dropped: no list may hold both.
    for name, pieces in (("preset-six", ["guard.two", "other.6"]), ("preset-seven", ["guard.two", "fam.a"]),
                         ("a-z", ["guard.five"]), ("ab", ["guard.five"]), ("preset-eight", ["guard.seven"])):
        pieces = pieces + ["base.core"]                    # base is in every preset: no family count of all of them
        (root / "loadout" / "presets" / f"{name}.json").write_text(json.dumps({"name": name, "pieces": pieces}), encoding="utf-8")
    (root / "pkg" / "fixture.py").write_text('TEXT = "def shared_helper(a): is in pkg/util.py"\n'
                                             'CODE = "def ghost_maker(x): return x"\n', encoding="utf-8")
    (root / "pkg" / "broken.py").write_text("def ghost_two(x):\n    return (\n", encoding="utf-8")   # does not parse
    (root / ".tools").mkdir()
    (root / ".tools" / "side.py").write_text("def ghost_three(x):\n    return x\n", encoding="utf-8")  # a dot folder
    (root / "pkg" / "short.py").write_text("def long_short(a):\n" + "    a = a + 1\n" * 30 + "    return a\n", encoding="utf-8")
    (root / "pkg" / "big.py").write_text('"""' + "filler\n" * (DEEP + 50) + '"""\n\n\n' + BIG_TAIL, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "--template="], cwd=root, check=True)


# The end of the selftest's big file, past DEEP: line 1 here is `def tail_big`. Line 4 is inside nested_big; line 8 is
# after nested_big has ended, so the def just above it is the wrong answer.
BIG_TAIL = ("def tail_big(a):\n    def nested_big(b):\n        q = b\n        q = q + 1\n        q = q + 2\n        return q\n"
            "    r = a\n    r = r + 1\n" + "    r = r + 2\n" * 6 + "    return nested_big(r)\n")




# Candidates sampled per kind in the selftest. 16 (the CLI's default) ran ~870 child processes: 397 s on Max's
# Windows PC, where each process start is slow (2026-12-12). 8 and 4 keep every check; 5 lost the random selftest's
# candidate, so 8 keeps a margin. The sampling is seeded: the same sheet every run.
PER, PER_HARD = 8, 4


def selftest() -> bool:
    """Against a made-up repo: 40 questions of at least 8 kinds; the same seed writes the same bytes, another seed other
    bytes; def and constant answers match an independent reading of the files; a random selftest is dropped; a key
    that disagrees with the truth is refused; a key that answers differently in two copies is refused."""
    checks = []
    with tempfile.TemporaryDirectory(prefix="sheets-selftest-") as tmp:
        repo = Path(tmp, "made")
        repo.mkdir()
        make_repo(repo)
        one, again, other = Path(tmp, "one.toml"), Path(tmp, "again.toml"), Path(tmp, "other.toml")
        stats = generate(repo, one, 27, 40, PER, ())
        generate(repo, again, 27, 40, PER, ())
        generate(repo, other, 28, 40, PER, ())
        checks.append(("same seed, same bytes", one.read_bytes() == again.read_bytes()))
        checks.append(("another seed, other bytes", one.read_bytes() != other.read_bytes()))
        sheet = tomllib.loads(one.read_text(encoding="utf-8"))["q"]
        kinds = {q["id"].rsplit("-", 1)[0] for q in sheet}
        checks.append((f"40 questions of {len(kinds)} kinds (at least 8)", len(sheet) == 40 and len(kinds) >= 8))
        selftest_made = stats["selftest_last"]["made"]
        checks.append(("the random selftest's key was dropped as nondeterministic",
                       selftest_made >= 1 and stats["selftest_last"]["nondeterministic"] >= 1
                       and "roll" not in one.read_text(encoding="utf-8")))
        copy = copy_for_bare_arm(repo, (), Path(tmp, "check"))
        ok_def = ok_const = True
        for q in sheet:
            if q["id"].startswith("def_file") or q["id"].startswith("constant"):
                name = q["ask"].split("`")[1]
                truth = exam_truth(copy, q, {})
                if q["id"].startswith("def_file"):
                    starts = [p for p in copy.rglob("*.py") if re.search(rf"^\s*def {name}\(", p.read_text(encoding="utf-8"), re.M)]
                    ok_def &= truth is not None and starts == [copy / truth]
                else:
                    value = [ast.literal_eval(line.split(" = ", 1)[1]) for line in (copy / q["ask"].split("`")[3]).read_text(
                        encoding="utf-8").splitlines() if line.startswith(f"{name} = ")][0]
                    ok_const &= truth == str(value)
        checks.append(("def_file answers name a file that holds the one def", ok_def))
        checks.append(("constant answers equal the value in the file", ok_const))
        good = {"kind": "x", "ask": "a", "key": key_of("print('at', 'x')"), "pick": "^at (.+)$", "expected": "y"}
        checks.append(("a key that disagrees with the truth is refused", validate(good, [copy, copy]) == "wrong"))
        checks.append(("a key that prints nothing is refused",
                       validate({**good, "key": key_of("print('nothing')"), "expected": None}, [copy, copy]) == "no key"))
        checks.append(("a key that answers differently in two copies is refused",
                       validate({**good, "key": key_of("import random\nprint('at', random.random())"), "expected": None},
                                [copy, copy]) == "nondeterministic"))
        checks.append(("a key holding a double quote is refused",
                       _refused(lambda: key_of('print("x")'))))
        hard = Path(tmp, "hard.toml")
        generate(repo, hard, 42, 30, PER_HARD, (), HARD_KINDS)
        asked = tomllib.loads(hard.read_text(encoding="utf-8"))["q"]
        checks.append((f"all {len(HARD_KINDS)} hard kinds asked", {q["id"].rsplit("-", 1)[0] for q in asked} == set(HARD_KINDS)))
        tail = DEEP + 50 + 4         # the line of `def tail_big`: the docstring's DEEP + 51 lines, then 2 blank ones
        known = {"hook_count": {"Stop": "4", "PreToolUse": "2"}, "hook_set": {"Stop": "guard.five, guard.four, guard.one, guard.two"},
                 "piece_set": {"only_in_two": "preset-seven, preset-six"},
                 "family_set": {"fam": "preset-0, preset-1, preset-2, preset-3, preset-4, preset-5, preset-seven",
                                "other": "preset-0, preset-1, preset-2, preset-3, preset-4, preset-5, preset-six"}, "piece_presets": {"only_in_two": "2", "only_in_five": "2", "only_in_seven": "1"},
                 "preset_set": {"guard.two": "preset-seven, preset-six", "fam.b": "preset-1, preset-2, preset-4, preset-5",
                                "fam.c": "preset-2, preset-5"},
                 "family_presets": {"fam": "7", "guard": "5", "other": "7"},
                 "deep_line": {str(tail + 3): "nested_big", str(tail + 7): "tail_big"},
                 "near_def": {"shared_helper": "pkg/util.py"}, "none_def": {"ghost_maker": "none"}}
        wrong = []
        for q in asked:
            kind, words = q["id"].rsplit("-", 1)[0], re.findall(r"`([^`]+)`", q["ask"])
            tag = (next((w for w in words if w in HOOK_EVENTS), None) if kind in ("hook_count", "hook_set") else
                   re.search(r"holds line (\d+)", q["ask"]).group(1) if kind == "deep_line" else words[0])
            if known[kind].get(tag) is None or exam_truth(copy, q, {}) != known[kind][tag]:
                wrong.append(q["id"])
        checks.append((f"every hard answer is the one the made-up repo was built to have (wrong: {wrong or 'none'})", not wrong))
        # The whole pool, not a sample: each guard that keeps a question fair or a trap in place is reached here.
        pool = candidates(copy, repo_files(copy, ()), (), random.Random(0), 10 ** 6, HARD_KINDS)
        off = [(c["kind"], c["expected"]) for c in pool if known[c["kind"]].get(
            (next((w for w in re.findall(r"`([^`]+)`", c["ask"]) if w in HOOK_EVENTS), None) if c["kind"] in ("hook_count", "hook_set")
             else re.search(r"holds line (\d+)", c["ask"]).group(1) if c["kind"] == "deep_line"
             else re.findall(r"`([^`]+)`", c["ask"])[0])) != str(c["expected"])]
        checks.append((f"every hard candidate in the whole pool has its built answer (off: {off or 'none'})", not off))
        lists = [c["expected"].split(", ") for c in pool if c["kind"] in ("hook_set", "preset_set", "piece_set", "family_set")]
        checks.append(("every list has 2 or more names and one A-to-Z order whatever a hyphen or a dot sorts as",
                       all(len(n) >= 2 and n == sorted(n) == sorted(n, key=lambda s: s.replace("-", "").replace(".", ""))
                           == sorted(n, key=lambda s: s.replace("-", " ").replace(".", " ")) for n in lists)))
        checks.append(("the Stop questions do not count SubagentStop: 4 files, guard.six in no list",
                       [c["expected"] for c in pool if c["kind"] == "hook_count" and "`Stop`" in c["ask"]] == [4, 4]
                       and not any("guard.six" in str(c["expected"]) for c in pool)))
        checks.append(("every deep_line question asks a line past 2,000, none in the short file",
                       all(int(re.search(r"holds line (\d+)", c["ask"]).group(1)) > DEEP and "short.py" not in c["ask"]
                           for c in pool if c["kind"] == "deep_line")))
        checks.append(("no def question asks a name whose def sits in an unparsed file or a dot folder",
                       not any("ghost_two" in c["ask"] or "ghost_three" in c["ask"] for c in pool)))
        n_presets = len(list((copy / PRESET_DIR).rglob("*.json")))
        checks.append(("no family count equals the number of presets, and no single-holder list is asked",
                       all(c["expected"] < n_presets for c in pool if c["kind"] == "family_presets")
                       and not any(c["kind"] == "piece_set" and "only_in_seven" in c["ask"] for c in pool)))
    for name, ok in checks:
        print(("ok   " if ok else "FAIL ") + name)
    return all(ok for _, ok in checks)


def _refused(call) -> bool:
    try:
        call()
    except AssertionError:
        return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("repo", nargs="?", help="the repo the sheet asks about")
    ap.add_argument("--out", help="the sheet file to write (TOML)")
    ap.add_argument("--seed", type=int, default=27)
    ap.add_argument("--count", type=int, default=48, help="questions in the sheet (40 or more for a paired test)")
    ap.add_argument("--per-kind", type=int, default=16, help="candidates tried per kind before the drops")
    ap.add_argument("--hide", default=None, help="a folder of the repo the copy leaves out (default: the folder the sheet is in)")
    ap.add_argument("--kinds", default=None, help="the kinds to ask, comma separated; `hard` for every kind of HARD_KINDS "
                    "(default: the 13 kinds of ticket 27)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    if not a.repo or not a.out:
        ap.error("a repo and --out are needed (or --selftest)")
    repo, out = Path(a.repo).resolve(), Path(a.out).resolve()
    if a.hide is not None:
        hide = (a.hide.strip("/") + "/",)
    else:
        try:
            hide = (out.parent.relative_to(repo).as_posix() + "/",)
        except ValueError:
            hide = ()
    kinds = HARD_KINDS if a.kinds == "hard" else tuple(a.kinds.split(",")) if a.kinds else KINDS
    unknown = [k for k in kinds if k not in KINDS + HARD_KINDS]
    if unknown:
        ap.error(f"no such kind: {', '.join(unknown)}")
    stats = generate(repo, out, a.seed, a.count, a.per_kind, hide, kinds)
    for kind in kinds:
        s = stats[kind]
        print(f"{kind:14} made {s['made']:3}  kept {s['kept']:3}  no key {s['no key']:3}  "
              f"nondeterministic {s['nondeterministic']:3}  wrong {s['wrong']:3}")
    print(f"wrote {out} with {stats['_chosen']} questions: " + ", ".join(f"{k} {v}" for k, v in stats["_counts"].items()))
    print(f"label {stats['_label']}")
    return 0 if stats["_chosen"] >= 40 else 1


if __name__ == "__main__":
    sys.exit(main())
