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

    python -B workshop/bench/sheetsGHM.py <repo> --out <sheet.toml> --kinds ... --closed

Closed book (ticket 50): bare haiku still got 81 of 82 hard questions, because it ran python in 50 of 82 transcripts
and computed each answer the way the key does. `--closed` asks the same questions (same seed, same ids, same order)
as build work under a sheet `settings` that denies Bash and PowerShell, the one way a sheet can take tools away
(benchGHM gives `settings` to build sessions only; `--max-turns` is fixed there, so no sheet can set a turn budget).
The session must find the answer with Read, Grep and Glob and write it to answer.txt; the key computes the truth with
the question's own code and grades the file by exam_grade's rule. Each closed key is also checked to pass the right
answer and fail a wrong one and no file. Quality floor, written before any paid run: haiku wrong on 15-40% of a sheet
of 30 or more, each miss read and fair. Measured: the selftest, the bench driving it with a stand-in session, and
bare haiku on the first 25 questions of each ticket 42 sheet closed: 25 of 25 and 25 of 25 right, no Bash run, about
twice the turns and cost of the open sheet. The floor was missed: closed book gives no headroom (ticket 50).

    python -B workshop/bench/sheetsGHM.py <repo> --close <sheet.toml> --out <closed.toml>

`--contract` writes a sheet from the surface snapshots: one question per `ghm` case (saved line count; exit code when non-zero),
each answer computed here and checked by running its key.

    python -B workshop/bench/sheetsGHM.py . --contract --out <sheet.toml>
    python -B workshop/bench/sheetsGHM.py . --contract --check <sheet.toml>     exit 1 if the sheet is stale

The sheet lives with the other exam sheets: workshop/vaults/wayfinder/first-whole-preset/sheets-contract.toml (35
questions on 2026-12-14). Bench it: benchGHM.py --exam . --questions <that file> --model haiku --arm bare. Its keys
read the snapshots in the copy, so a snapshot re-pinned since is graded by what it says then; a case added since is
not asked until the sheet is written again (a new label), which --check says.

    python -B workshop/bench/sheetsGHM.py . --twins --out workshop/vaults/wayfinder/first-whole-preset/recall-exam-hard.toml
    python -B workshop/bench/sheetsGHM.py --twins-selftest

`--twins` writes hard twins of recall-exam's four ceiling questions (itemsGHM: 97-99% RIGHT): the same code, found by
the same description, but each answer must be read or run out of it (the order forms writes rules in, what find_piece
returns for a path or a family, which of three `replay`s acts, which paths the rule guard covers). Each truth is
computed twice, by running the repo's own function in the key and by the rule written out here (recall_twins), and a
twin whose two disagree is dropped.

`--close` closes a sheet already written: the same ids, asks and order, each key run once at the sheet's base and its
closed key checked as above, in about 20 minutes for 42 questions in place of a new draw.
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
import benchGHM  # noqa: E402
from benchGHM import COPY_SKIP, NOMACHINE, NUMBER_HEDGED, NUMBER_SAID, exam_grade, exam_truth  # noqa: E402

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


# Closed book (ticket 50). Ticket 42's bare haiku ran python in 50 of 82 transcripts and computed the answer the way
# the key does. A closed question is the same question as `build` work, because only a build session gets the sheet's
# `settings` (benchGHM exam(): a plain question is asked with none): the sheet denies Bash and PowerShell, so the
# session has Read, Grep, Glob, Edit and Write, and must find the answer by reading. It writes the answer to ANSWER;
# the key computes the truth with the question's own code (its `print` caught) and exits 0 only when the file's last
# line is that truth, by the rule exam_grade uses (a number: read whole, NUMBER_SAID; else the same words).
ANSWER = "answer.txt"
CLOSED_SETTINGS = {"permissions": {"deny": ["Bash", "PowerShell"]}}
CLOSED_TOML = 'settings = {permissions = {deny = ["Bash", "PowerShell"]}}'      # the selftest reads it back
CLOSED_ASK = ("\n\nYou cannot run commands here (Bash and PowerShell are off): find the answer with Read, Grep and Glob. "
              f"Then write the answer, and nothing else, as the only line of a new file `{ANSWER}` at the repo root. "
              "Change no other file.")
CLOSED_HEAD = "SAID = []\ndef print(*a):\n    SAID.append(' '.join(str(x) for x in a))\n"
CLOSED_TAIL = ("import re\n"
               "def plain(t):\n"
               "    t = ' '.join(t.split()).strip('`*' + chr(34) + chr(39) + ' ')\n"
               "    t = re.sub('^(final )?answer *[:=-] *', '', t, flags=re.I)\n"
               "    return ' '.join(t.strip('`*' + chr(34) + chr(39) + ' .').split()).lower()\n"
               "TRUE = plain([s for s in SAID if s.startswith({word!r} + ' ')][-1][{cut}:])\n"
               "try:\n"
               f"    LINES = [s for s in open({ANSWER!r}, encoding='utf-8', errors='replace').read().splitlines() if s.strip()]\n"
               "except OSError:\n"
               "    LINES = []\n"
               "GOT = plain(LINES[-1]) if LINES else ''\n"
               "if re.fullmatch('-?[0-9]+([.][0-9]+)?', TRUE):\n"
               "    G = re.sub('[`*]', '', GOT)\n"
               "    N = None if re.search({hedged!r}, G) else re.fullmatch({said!r}, G)\n"
               "    OK = N is not None and float(N.group(1).replace(',', '')) == float(TRUE)\n"
               "else:\n"
               "    OK = GOT == TRUE\n"
               "import sys\n"
               "sys.stdout.write('said ' + GOT + chr(10) + 'true ' + TRUE + chr(10))\n"
               "raise SystemExit(0 if OK else 1)\n")


def closed(cand: dict) -> dict:
    """The closed-book form of a candidate: the ask with CLOSED_ASK, `build`, and a key that grades ANSWER against the
    truth the candidate's own key computes. Its `pick` word (`at`, `n`, `set`) says which printed line holds the truth."""
    word = re.match(r"\^(\w+) ", cand["pick"]).group(1)
    code = cand["key"][len('python -B -c "'):-1]
    return {**cand, "ask": cand["ask"] + CLOSED_ASK, "build": True,
            "key": key_of(CLOSED_HEAD + code + CLOSED_TAIL.format(word=word, cut=len(word) + 1, said=NUMBER_SAID, hedged=NUMBER_HEDGED))}


def closed_holds(cand: dict, copy: Path) -> str:
    """'kept' when the closed key passes with the expected answer in ANSWER and fails with a wrong one and with none;
    else which of the three went wrong. The copy is left as it was."""
    target = copy / ANSWER

    def grade(text):
        if text is None:
            target.unlink(missing_ok=True)
        else:
            target.write_text(text + "\n", encoding="utf-8")
        words = cand["key"].split(" ", 3)
        done = subprocess.run([sys.executable, "-B", "-c", words[3][1:-1]], cwd=copy, capture_output=True, text=True)
        target.unlink(missing_ok=True)
        return done.returncode == 0
    if not grade(str(cand["expected"])):
        return "closed: the right answer fails"
    if grade(str(cand["expected"]) + "9") or grade("none" if str(cand["expected"]) != "none" else "pkg/none.py"):
        return "closed: a wrong answer passes"
    if grade(None):
        return "closed: no answer passes"
    return "kept"


def close_sheet(repo: Path, opened: Path, out: Path, workers: int = 3) -> dict:
    """The closed-book twin of a sheet already written (`--close`): the same questions, ids and order, each made
    closed() and kept only when its key computes an answer and closed_holds, in a copy made as the exam makes it
    (the sheet's base from base.txt, its folder left out). Far cheaper than generate(book=True): no candidate is drawn
    again. Writes `out` (its header says which sheet it closes) and returns {"kept", "dropped", "truth", "_label"}:
    `truth` is each question's answer in the copy, so a caller can see which commit and which files it was read from."""
    from concurrent.futures import ThreadPoolExecutor
    import queue
    text = opened.read_text(encoding="utf-8")
    sheet = benchGHM.sheet_of(opened, text)
    hidden = {opened.parent.resolve()}
    head = [line for line in text.split("\n[[q]]")[0].splitlines() if line.startswith("#")]
    with tempfile.TemporaryDirectory(prefix="sheets-close-") as tmp:
        copies: queue.Queue = queue.Queue()
        for n in range(max(1, workers)):
            copy = Path(tmp, f"c{n}")
            if not (sheet.get("base") and benchGHM.exam_base(repo, str(sheet["base"]), copy, hidden)):
                copy_for_bare_arm(repo, tuple(p.relative_to(repo.resolve()).as_posix() + "/" for p in hidden
                                              if p.is_relative_to(repo.resolve())), copy)
            shutil.rmtree(copy / ".claude", ignore_errors=True)
            copies.put(copy)

        def one(q: dict):
            copy = copies.get()
            try:
                truth = exam_truth(copy, q, {})
                if truth is None:
                    return q["id"], None, "no key", None
                cand = closed({"ask": q["ask"], "key": q["key"], "pick": q["pick"], "expected": truth})
                return q["id"], cand, closed_holds(cand, copy), truth
            finally:
                copies.put(copy)
        with ThreadPoolExecutor(max(1, workers)) as pool:
            done = list(pool.map(one, sheet.get("q") or []))
    body, dropped = [], {}
    for qid, cand, verdict, _ in done:
        if verdict != "kept":
            dropped[qid] = verdict
            continue
        body += ["[[q]]", f"id = {json.dumps(qid)}", f"ask = {toml_text(cand['ask'])}", "build = true",
                 f"key = {toml_text(cand['key'])}", f"pick = {toml_text(cand['pick'])}", ""]
    lines = head + [f"# Closed book (ticket 50): {opened.name} with Bash and PowerShell denied; each question is build "
                    f"work and the answer goes in {ANSWER}.", CLOSED_TOML, ""] + body
    result = "\n".join(lines)
    out.write_text(result, encoding="utf-8", newline="\n")
    return {"kept": len(done) - len(dropped), "dropped": dropped, "truth": {qid: truth for qid, _, _, truth in done},
            "_label": f"{out.name} {hashlib.sha256(result.encode()).hexdigest()[:12]}"}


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


def generate(repo: Path, out: Path, seed: int, count: int, per_kind: int, hide: tuple, kinds: tuple = KINDS,
             book: bool = False) -> dict:
    """Writes the sheet and returns the counts: per kind, what was made, kept, and why each dropped one went. With
    `book` (closed book) each kept question is also made closed() and kept only when closed_holds in the first copy."""
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory(prefix="sheets-") as tmp:
        first, second = Path(tmp, "a"), Path(tmp, "b")
        copy_for_bare_arm(repo, hide, first)
        copy_for_bare_arm(repo, hide, second)
        cands = candidates(first, repo_files(first, hide), hide, rng, per_kind, kinds)
        stats = {k: {"made": 0, "kept": 0, "no key": 0, "nondeterministic": 0, "wrong": 0, "closed": 0} for k in kinds}
        kept: dict = {k: [] for k in kinds}
        for cand in cands:
            verdict = validate(cand, [first, second])
            if verdict == "kept" and book:
                cand = closed(cand)
                verdict = "kept" if closed_holds(cand, first) == "kept" else "closed"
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
    text = render(chosen, repo.name, seed, counts, hide, book)
    out.write_text(text, encoding="utf-8", newline="\n")
    stats["_label"] = f"{out.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}"
    stats["_chosen"] = len(chosen)
    stats["_counts"] = counts
    return stats


FOLD = 1000      # longest line toml_text writes before it folds one


def toml_text(value: str) -> str:
    """A TOML string for `value`. With no line break in it, one JSON-style string. With line breaks (a key's Python
    program), a multi-line string that keeps each line of the program on a line of its own: written as one escaped
    string, a key was a line of up to 11,000 characters, and Read cuts a line at 2000 (optometrist `wide`)."""
    if "\n" not in value:
        return json.dumps(value)
    body = value.replace("\\", "\\\\").replace('"', '\\"')
    body = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", lambda m: f"\\u{ord(m.group()):04x}", body)
    lines = []
    for line in body.split("\n"):       # a program line itself over FOLD: a backslash at the end of a TOML line
        out, width = [], 0              # joins it to the next with nothing between, so break before a non-blank
        for token in re.findall(r"\\u[0-9a-f]{4}|\\.|.", line):
            if width >= FOLD and token not in (" ", "\t"):
                out.append("\\\n")
                width = 0
            out.append(token)
            width += len(token)
        lines.append("".join(out))
    return '"""\n' + "\n".join(lines) + '"""'       # TOML drops the line break right after the opening quotes


def reformat(sheet: Path) -> str:
    """Write a sheet made before toml_text again, its `ask`, `key` and `pick` lines as toml_text writes them. Every
    value parses back the same or nothing is written. The text changes, so its label (name and sha256) does too."""
    old = sheet.read_text(encoding="utf-8")
    lines = []
    for line in old.split("\n"):
        name = line.split(" = ", 1)[0]
        if name in ("ask", "key", "pick") and line.startswith(name + ' = "') and not line.startswith(name + ' = """'):
            line = f"{name} = {toml_text(tomllib.loads(line)[name])}"
        lines.append(line)
    new = "\n".join(lines)
    if tomllib.loads(new) != tomllib.loads(old):
        raise SystemExit(f"{sheet}: the reformatted sheet parses to other values; nothing written")
    if new != old:
        sheet.write_text(new, encoding="utf-8", newline="\n")
    return f"{sheet.name} {hashlib.sha256(new.encode()).hexdigest()[:12]}"


def render(chosen: list, repo_name: str, seed: int, counts: dict, hide: tuple, book: bool = False) -> str:
    head = [
        f"# Question sheet made by workshop/bench/sheetsGHM.py for {repo_name}: seed {seed}, {len(chosen)} questions.",
        "# Kinds: " + ", ".join(f"{k} {counts[k]}" for k in KINDS + HARD_KINDS + tuple(sorted(set(counts) - set(KINDS + HARD_KINDS)))
                                if k in counts) + ".",
        "# Each key runs in an untouched copy of the repo at grading time and is checked twice before it is kept.",
        "# Frozen: this file is the sheet. Its label is its name and the sha256 of its text, so an edit makes a new label.",
        "# Run: python -B workshop/bench/benchGHM.py --exam . --questions <this file> --model haiku --arm bare",
        f"# The copy leaves out: {', '.join(hide) if hide else 'nothing beyond the copy rules'}.",
        *([f"# Closed book: each question is build work with Bash and PowerShell denied; the answer goes in {ANSWER}.",
           CLOSED_TOML]
          if book else []),
        "",
    ]
    body = []
    for number, (kind, cand) in enumerate(chosen, 1):
        body += ["[[q]]", f'id = {json.dumps(f"{kind}-{number:02d}")}', f"ask = {toml_text(cand['ask'])}",
                 *(["build = true"] if cand.get("build") else []),
                 f"key = {toml_text(cand['key'])}", f"pick = {toml_text(cand['pick'])}", ""]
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
        odd = 'python -c "a = \'\\\\x\'\nb = """q"""\r\n\tc\\\n"\n'
        checks.append(("toml_text reads back the same, line by line",
                       tomllib.loads(f"k = {toml_text(odd)}")["k"] == odd and "\n" in toml_text(odd)
                       and tomllib.loads(f"k = {toml_text('one')}")["k"] == "one"))
        long = "x = 1\n" + ("ab \\\" \t" * 700) + "  \n"
        checks.append(("toml_text folds a program line over FOLD and reads it back the same",
                       tomllib.loads(f"k = {toml_text(long)}")["k"] == long
                       and max(len(line) for line in toml_text(long).splitlines()) <= FOLD + 10))
        checks.append(("no line of a sheet is over 2000 characters",
                       max(len(line) for line in one.read_text(encoding="utf-8").splitlines()) <= 2000))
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
        # Closed book (ticket 50): the same seed asks the same questions, as build work, graded by the bench itself.
        shut = Path(tmp, "closed")
        shut.mkdir()
        generate(repo, shut / "closed.toml", 42, 30, 16, (), HARD_KINDS, True)
        sheet = benchGHM.sheet_of(shut / "closed.toml", (shut / "closed.toml").read_text(encoding="utf-8"))
        truth = {q["ask"] + CLOSED_ASK: exam_truth(copy, q, {}) for q in asked}
        checks.append(("closed: the same questions as the open sheet of that seed, each build work, Bash denied, each ask "
                       f"saying so and naming `{ANSWER}`",
                       [q["id"] for q in sheet.get("q", [])] == [q["id"] for q in asked] and all(q.get("build") for q in sheet["q"])
                       and all(f"`{ANSWER}`" in q["ask"] and "(Bash and PowerShell are off)" in q["ask"] for q in sheet["q"])
                       and set(truth) == {q["ask"] for q in sheet["q"]} and sheet.get("settings") == CLOSED_SETTINGS))
        given, said = [], {}

        def sit(work: Path, ask: str, model: str = "", sources: str = "", build=False, **how) -> dict:   # a session that writes
            given.append(how.get("settings"))  # where the ask says to write, as a model would: no file named, none written
            told = re.search(r"as the only line of a new file `([^`]+)` at the repo root", ask)
            if said["form"] is not None and told:
                (work / told.group(1)).write_text(said["form"].format(truth[ask]) + "\n", encoding="utf-8")
            return {"answer": "", "tokens": 0, "seconds": 0, "cost": 0.0}
        scores = {}
        for form in ("{}", "Answer: `{}`.", "{}9", "about {} of them", "The count is not {}.", "{0}9\n{0}", None):
            said["form"] = form
            record = shut / f"record-{len(scores)}.txt"
            benchGHM.exam(repo, sheet, "none", record, ask=sit, quiet=True)
            scores[form] = record.read_text(encoding="utf-8").split(" | ")[3]
        n, counts = len(sheet.get("q", [])), sum(str(t).isdigit() for t in truth.values())
        checks.append((f"closed: graded by the bench, the truth passes {n} of {n}, said with a lead-in too or as the last of two lines; words around it "
                       f"pass only a number ({counts}), as exam_grade has it; a wrong answer, a denial and no file pass none (got {scores})",
                       0 < counts < n and scores == {"{}": f"{n}/{n} right", "Answer: `{}`.": f"{n}/{n} right", "{}9": f"0/{n} right",
                                                     "about {} of them": f"{counts}/{n} right", "{0}9\n{0}": f"{n}/{n} right",
                                                     "The count is not {}.": f"0/{n} right", None: f"0/{n} right"}
                       and given == [CLOSED_SETTINGS] * (7 * n)))
        # --close: an open sheet already written gives the same closed questions as the closed generate of its seed.
        twin = close_sheet(repo, hard, shut / "twin.toml", workers=2)
        made = tomllib.loads((shut / "twin.toml").read_text(encoding="utf-8"))
        checks.append((f"--close: the open hard sheet closed after the fact is the closed sheet of its seed, question for "
                       f"question ({twin['kept']} kept, dropped {twin['dropped'] or 'none'})",
                       not twin["dropped"] and made.get("settings") == CLOSED_SETTINGS
                       and [{k: q.get(k) for k in ("id", "ask", "build", "key", "pick")} for q in made["q"]]
                       == [{k: q.get(k) for k in ("id", "ask", "build", "key", "pick")} for q in sheet["q"]]))
        # closed_holds, on two hand-made keys (a key's code ends in a new line, as every drawn key's does): one ends before the grade (any answer passes), one passes with no file.
        loose = {"ask": "a", "key": key_of("print('n', 3)\nraise SystemExit(0)\n"), "pick": "^n (.+)$", "expected": "3"}
        blind = {**loose, "key": key_of("print('n', 3)\nimport os\nif not os.path.exists('answer.txt'):\n    raise SystemExit(0)\n")}
        holds = [closed_holds(closed(c), copy) for c in (loose, blind, {**loose, "key": key_of("print('n', 9)\nprint('n', 3)\n")})]
        checks.append((f"closed_holds refuses a key a wrong answer passes and one no file passes, keeps a sound one that prints twice and means the last ({holds})",
                       holds == ["closed: a wrong answer passes", "closed: no answer passes", "kept"]))
        # --close on a repo with history: the sheet's folder pins commit A in base.txt and holds a def of ghost_maker;
        # commit B (HEAD) adds pkg/ghost.py with another. Read at A with the folder left out, ghost_maker is still none.
        # The sheet is the open hard sheet with one pick bent (its key proves no answer) and the two keys above added.
        based = Path(tmp, "based")
        shutil.copytree(repo, based)
        (based / "sheets").mkdir()
        (based / "sheets" / "hold.py").write_text("def ghost_maker(x):\n    return x\n", encoding="utf-8")
        bent = hard.read_text(encoding="utf-8").replace('pick = "^n ', 'pick = "^nope ', 1) + "".join(
            f"\n[[q]]\nid = {json.dumps(qid)}\nask = {json.dumps(c['ask'])}\nkey = {json.dumps(c['key'])}\npick = {json.dumps(c['pick'])}\n"
            for qid, c in (("loose-1", loose), ("blind-1", blind)))
        (based / "sheets" / "open.toml").write_text(bent, encoding="utf-8")
        git = ["git", *NOMACHINE, "-c", "user.name=sheets", "-c", "user.email=sheets@localhost"]
        subprocess.run(git + ["add", "-A"], cwd=based, check=True, capture_output=True)
        subprocess.run(git + ["commit", "-q", "--no-verify", "-m", "A"], cwd=based, check=True, capture_output=True)
        first = subprocess.run(["git", "rev-parse", "HEAD"], cwd=based, capture_output=True, text=True).stdout.strip()
        (based / "sheets" / "base.txt").write_text(f"open.toml = {first}\n", encoding="utf-8")
        (based / "pkg" / "ghost.py").write_text("def ghost_maker(x):\n    return x\n", encoding="utf-8")
        subprocess.run(git + ["add", "-A"], cwd=based, check=True, capture_output=True)
        subprocess.run(git + ["commit", "-q", "--no-verify", "-m", "B"], cwd=based, check=True, capture_output=True)
        refused = close_sheet(based, based / "sheets" / "open.toml", shut / "bent-closed.toml", workers=2)
        bent_id = next(q["id"] for q in benchGHM.sheet_of(based / "sheets" / "open.toml", bent)["q"] if q["pick"].startswith("^nope "))
        checks.append((f"--close: a question whose key proves no answer, one a wrong answer passes and one no file passes "
                       f"are dropped, not closed ({refused['dropped']})",
                       refused["dropped"] == {bent_id: "no key", "loose-1": "closed: a wrong answer passes",
                                              "blind-1": "closed: no answer passes"}
                       and refused["kept"] == twin["kept"] - 1
                       and [q["id"] for q in tomllib.loads((shut / "bent-closed.toml").read_text(encoding="utf-8"))["q"]]
                       == [q["id"] for q in asked if q["id"] != bent_id]))
        ghost = next(q for q in asked if "`ghost_maker`" in q["ask"])
        now = exam_truth(copy_for_bare_arm(based, ("sheets/",), Path(tmp, "now")), ghost, {})
        checks.append((f"--close: each answer is read at the base in base.txt with the sheet's folder left out (ghost_maker: "
                       f"{refused['truth'].get(ghost['id'])} at the base, {now} at HEAD)",
                       now == "pkg/ghost.py" and refused["truth"][ghost["id"]] == "none"
                       and all(refused["truth"][q["id"]] == exam_truth(copy, q, {}) for q in asked if q["id"] != bent_id)))
    for name, ok in checks:
        print(("ok   " if ok else "FAIL ") + name)
    return all(ok for _, ok in checks)


def _refused(call) -> bool:
    try:
        call()
    except AssertionError:
        return True
    return False


def contract_questions(repo: Path) -> list:
    """One question per `ghm` case pinned in surface/cases.txt, its answer computed here from the snapshot: how many
    lines the saved output has (`lines N`), and for a case that exits non-zero, which exit code (`exit N`)."""
    folder = repo / "workshop" / "bench" / "surface"
    out = []
    for line in (folder / "cases.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#") or "|" not in line:
            continue
        name, args = (x.strip() for x in line.split("|", 1))
        snap = folder / f"{name}.txt"
        if not snap.is_file():
            continue
        text = snap.read_text(encoding="utf-8")
        path = f"workshop/bench/surface/{name}.txt"
        body = f"import pathlib,re; t=pathlib.Path('{path}').read_text(encoding='utf-8'); "
        out.append({"ask": f"The surface test pins the output of `ghm {args}` in {path}. How many lines does that saved file have?",
                    "key": f'python -c "{body}print(\'lines\', t.count(chr(10)))"', "pick": r"^lines (\d+)$",
                    "expected": str(text.count("\n"))})
        code = re.findall(r"\[exit (\d+)\]\s*$", text)
        if code and code[-1] != "0":
            out.append({"ask": f"The surface test pins `ghm {args}` in {path}. What exit code does that saved file record?",
                        "key": f'python -c "{body}print(\'exit\', re.findall(r\'\\[exit (\\d+)\\]\', t)[-1])"',
                        "pick": r"^exit (\d+)$", "expected": code[-1]})
    return out


def contract_text(repo: Path) -> tuple[str, int, int]:
    """(the contract sheet's text, questions kept, dropped); a question whose key, run in the repo, does not print the
    computed truth is dropped. The repo is named by its main checkout (a worktree's name would change the label)."""
    kept, dropped = [], []
    for cand in contract_questions(repo):
        run = subprocess.run(cand["key"], shell=True, cwd=repo, capture_output=True, text=True, timeout=60)
        got = re.search(cand["pick"], run.stdout.strip(), re.M)
        (kept if got and got.group(1) == cand["expected"] else dropped).append(cand)
    common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=repo,
                            capture_output=True, text=True).stdout.strip()
    name = Path(common).parent.name if common else repo.name
    return render([("contract", c) for c in kept], name, 0, {"contract": len(kept)}, ()), len(kept), len(dropped)


def contract_sheet(repo: Path, out: Path) -> dict:
    """Write the contract sheet to out (contract_text)."""
    text, kept, dropped = contract_text(repo)
    out.write_text(text, encoding="utf-8", newline="\n")
    return {"kept": kept, "dropped": dropped}


def contract_stale(repo: Path, sheet: Path) -> list[str]:
    """Why the sheet on disk is not what --contract writes now (a surface case added, renamed or re-pinned), or []."""
    if not sheet.is_file():
        return [f"{sheet} is not there: python -B workshop/bench/sheetsGHM.py . --contract --out {sheet.as_posix()}"]
    now, _, dropped = contract_text(repo)
    if now == sheet.read_text(encoding="utf-8"):
        return [f"{dropped} questions dropped (a key that does not print its truth)"] * bool(dropped)
    asked = lambda text: {q["ask"] for q in tomllib.loads(text).get("q", [])}
    gone, new = asked(sheet.read_text(encoding="utf-8")) - asked(now), asked(now) - asked(sheet.read_text(encoding="utf-8"))
    return ([f"STALE: {sheet.name} differs from what --contract writes now ({len(new)} questions new, {len(gone)} gone); "
             "write it again with --contract --out, a new label"] + [f"  new: {a}" for a in sorted(new)[:5]]
            + [f"  gone: {a}" for a in sorted(gone)[:5]])


def contract_sheet_selftest() -> bool:
    """A planted surface with a zero-exit and a failing case: two true questions, and a lying key is dropped."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        folder = repo / "workshop" / "bench" / "surface"
        folder.mkdir(parents=True)
        (folder / "cases.txt").write_text("# c\n01-a | a\n02-b | b {ws}\n03-gone | gone\n", encoding="utf-8")
        (folder / "01-a.txt").write_text("# command: ghm a\nhi\n[exit 0]\n", encoding="utf-8")
        (folder / "02-b.txt").write_text("# command: ghm b\nREFUSED\n[exit 1]\n", encoding="utf-8")
        got = contract_questions(repo)
        assert [c["expected"] for c in got] == ["3", "3", "1"], got
        res = contract_sheet(repo, repo / "out.toml")
        assert res == {"kept": 3, "dropped": 0}, res
        sheet = tomllib.loads((repo / "out.toml").read_text(encoding="utf-8"))
        assert [q["id"] for q in sheet["q"]] == ["contract-01", "contract-02", "contract-03"], sheet
        (folder / "02-b.txt").write_text("# command: ghm b\nREFUSED\n[exit 1]\n", encoding="utf-8")
        assert contract_stale(repo, repo / "out.toml") == [], contract_stale(repo, repo / "out.toml")
        assert "Kinds: contract 3." in (repo / "out.toml").read_text(encoding="utf-8")
        (folder / "cases.txt").write_text("# c\n01-a | a\n02-b | b {ws}\n04-new | new\n", encoding="utf-8")
        (folder / "04-new.txt").write_text("# command: ghm new\nx\n[exit 0]\n", encoding="utf-8")
        said = contract_stale(repo, repo / "out.toml")
        assert said and said[0].startswith("STALE") and "1 questions new" in said[0], said
        assert "is not there" in contract_stale(repo, repo / "none.toml")[0]
        liar = dict(got[0], expected="99")
        assert not re.search(liar["pick"], "lines 3") or re.search(liar["pick"], "lines 3").group(1) != liar["expected"]
    return True


# ---- hard twins of recall-exam's ceiling questions (--twins) -----------------------------------------------------
# itemsGHM (2026-12-14) found where-forms, where-replay, where-find-piece and where-rule-names at the ceiling: 97-99%
# RIGHT over 77 runs of 11 arms, so they part no arms on RIGHT. Each twin asks after the same piece of code, found by
# the same description, but its answer needs the code READ or RUN, not only found, and each carries a trap (TWIN_WHY).
# The key loads the module that defines the function (found by ast, as HEAD reads the copy) and calls it; the truth is
# computed here a second way, from the copy's files, by rules written out in Python: where the two disagree (the
# code changed what it does) the question is dropped, never asked with a wrong key.

TWIN_WHY = {
    "where-forms-order": "the order is spelled form by form, each in both shells; a non-Bash rule passes as it is",
    "where-forms-count": "`Bash(git)` gets no `git -C` form (no space after git); a non-shell rule counts once",
    "where-replay-all": "four files hold the text of a replay def: one only inside a string (a test's fake), so grep says four",
    "where-replay-span": "three functions are named replay; only one has a session make one tool call",
    "where-find-piece-path": "a path is read by its last part, and a `+option` falls back to the piece without it",
    "where-find-piece-family": "a family name is no piece: it raises, though a folder of that name exists",
    "where-rule-names-count": "the set spans two lines; a copy of the guard in .claude is not in the copy",
    "where-rule-names-paths": "names match without case, by the last part only; rule folders match anywhere in the path",
}
TWIN_LOAD = ("import importlib.util\n"
             "def load(name):\n"
             f"    hits = [rel for rel, tree in FILES if any(isinstance(n, {FUNC}) and n.name == name for n in ast.walk(tree))]\n"
             "    assert len(hits) == 1, hits\n"
             "    spec = importlib.util.spec_from_file_location('twin_' + name, hits[0])\n"
             "    module = importlib.util.module_from_spec(spec)\n"
             "    spec.loader.exec_module(module)\n"
             "    return module\n")
TWIN_SKIP = ("workshop/archived/",)      # old files, as recall-exam's own keys leave out (`'archived' not in p.parts`)
TWIN_FORMS_IN = (["Bash(git push *)", "Read(./.env)"], ["Bash(git)", "Bash(git log *)", "Bash(rm -rf *)", "Edit(.env)"])
TWIN_PATHS = ("docs/CLAUDE.md", "notes/claude.md.bak", ".github/copilot-instructions.md", "src/.cursor/rules/a.mdc",
              "x.cursorrules", ".clinerules/readme.txt", "GEMINI.MD", "agents.md/notes.txt")


def twin_forms(rules: list) -> list:
    """forms' rule, written out here: each Bash rule in both shells, a git one also as `git -C * ...`."""
    out = []
    for rule in rules:
        typed = rule[5:-1] if rule.startswith("Bash(") and rule.endswith(")") else ""
        if not typed:
            out.append(rule)
            continue
        for form in [typed] + ([typed.replace("git ", "git -C * ", 1)] if typed.startswith("git ") else []):
            out += [f"Bash({form})", f"PowerShell({form})"]
    return out


def twin_piece(root: Path, name: str) -> str:
    """find_piece's rule, written out here: the last part of a path; the name, then the name before `+`; the one
    folder under loadout/ of that name holding an install.py; `error` for none or two."""
    name = name.replace("\\", "/").rstrip("/").split("/")[-1]
    folders: dict = {}
    for path in sorted((root / "loadout").rglob("install.py")):
        if "__pycache__" not in path.parts:
            folders.setdefault(path.parent.name, []).append(path.parent.relative_to(root).as_posix())
    for want in dict.fromkeys([name, name.split("+")[0]]):
        hits = folders.get(want, [])
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            return "error"
    return "error"


def recall_twins(root: Path, hide: tuple) -> list:
    """The twins whose truth this copy allows, each {id, twin_of, ask, key, pick, expected}. A twin is left out when
    its premise fails here (forms defined twice, no replay that makes a tool call, no unique dotted piece...)."""
    hide = tuple(hide) + TWIN_SKIP
    trees = repo_files(root, hide)
    functions = defs(trees, (ast.FunctionDef, ast.AsyncFunctionDef))
    head = HEAD.format(skip=COPY_SKIP, hide=hide)
    out = []

    def add(qid, twin_of, ask, code, pick, expected):
        out.append({"id": qid, "twin_of": twin_of, "ask": ask, "key": key_of(head + code), "pick": pick,
                    "expected": str(expected), "why": TWIN_WHY[qid]})
    forms_ask = ("Find the function in this repository (outside `workshop/archived/`) that writes one permission rule for "
                 "Bash, for PowerShell and for `git -C` (this question does not name it). ")
    if len(functions.get("forms", [])) == 1:
        rules = TWIN_FORMS_IN[0]
        add("where-forms-order", "where-forms", forms_ask + f"What list does it return for the input `{rules!r}`? Give "
            "each rule it returns, in the order it returns them, separated by a space, a bar and a space (` | `).",
            f"print('got', ' | '.join(load('forms').forms({rules!r})))\n", "^got (.+)$", " | ".join(twin_forms(rules)))
        rules = TWIN_FORMS_IN[1]
        add("where-forms-count", "where-forms", forms_ask + f"How many rules does it return for the input `{rules!r}`? "
            "Give the number.", f"print('n', len(load('forms').forms({rules!r})))\n", "^n (\\d+)$", len(twin_forms(rules)))
    replays = sorted(rel for rel, _ in functions.get("replay", []))
    if len(replays) >= 2 and one_order(replays):
        add("where-replay-all", "where-replay", "Which Python files in this repository define a function named `replay` "
            "with a `def` statement in their own code (text inside a string or a comment does not count; leave out "
            f"folders whose name starts with a dot, and `workshop/archived/`)? Give their paths from the repo root {LIST_WORDS}.",
            f"print('at', ', '.join(sorted(rel for rel, tree in FILES if any(isinstance(n, {FUNC}) and n.name == 'replay' "
            "for n in ast.walk(tree)))))\n", "^at (.+)$", ", ".join(replays))
    acting = [node for _, node in functions.get("replay", []) if "make one tool call" in " ".join((ast.get_docstring(node) or "").split())]
    if len(acting) == 1:
        add("where-replay-span", "where-replay", "Several Python files (outside `workshop/archived/`) define a function "
            "named `replay`. Take the one "
            "that has a real Claude Code session make one tool call. How many lines does that function span, from its "
            "`def` line to its last line, both counted? Give the number.",
            f"F = [n for rel, tree in FILES for n in ast.walk(tree) if isinstance(n, {FUNC}) and n.name == 'replay' "
            "and 'make one tool call' in ' '.join((ast.get_docstring(n) or '').split())]\n"
            "assert len(F) == 1\nprint('n', F[0].end_lineno - F[0].lineno + 1)\n", "^n (\\d+)$",
            acting[0].end_lineno - acting[0].lineno + 1)
    if len(functions.get("find_piece", [])) == 1:
        pieces = sorted(p for p in {f.parent.name for f in (root / "loadout").rglob("install.py")} if "." in p
                        and twin_piece(root, p) != "error")
        piece = "rtk.base" if "rtk.base" in pieces else (pieces[0] if pieces else None)
        piece_ask = ("Find the function in this repository (outside `workshop/archived/`) that turns a piece's name, like "
                     "`rtk.base`, into the piece's folder (this question does not name it). ")
        call = ("import pathlib\ntry:\n    got = load('find_piece').find_piece({arg!r})\n"
                "    print('got', got.resolve().relative_to(pathlib.Path.cwd().resolve()).as_posix())\n"
                "except Exception:\n    print('got error')\n")
        if piece:
            arg = f"kits/old-place/{piece}+fast"
            add("where-find-piece-path", "where-find-piece", piece_ask + f"What does it return for `{arg}`? Give the "
                "folder as a path from the repo root, or `error` if it raises an error.", call.format(arg=arg),
                "^got (.+)$", twin_piece(root, arg))
            family = piece.split(".")[0]
            add("where-find-piece-family", "where-find-piece", piece_ask + f"What does it return for `{family}`? Give "
                "the folder as a path from the repo root, or `error` if it raises an error.", call.format(arg=family),
                "^got (.+)$", twin_piece(root, family))
    holders = []
    for rel, tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "RULE_NAMES" for t in node.targets):
                holders.append((rel, tree, node))
    if len(holders) == 1 and len(functions.get("is_rule_file", [])) == 1:
        _, tree, node = holders[0]
        names = ast.literal_eval(node.value)
        dirs = next((ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign)
                     and any(getattr(t, "id", None) == "RULE_DIRS" for t in n.targets)), ())
        guard_ask = ("A guard in this repository (outside `workshop/archived/`) refuses to let a session write rule files (CLAUDE.md, AGENTS.md and the "
                     "like); its Python file holds the set of those file names. ")
        add("where-rule-names-count", "where-rule-names", guard_ask + "How many names does that set hold? Give the number.",
            "N = [ast.literal_eval(n.value) for rel, tree in FILES for n in ast.walk(tree) if isinstance(n, ast.Assign) "
            "and any(getattr(t, 'id', None) == 'RULE_NAMES' for t in n.targets)]\nassert len(N) == 1\nprint('n', len(N[0]))\n",
            "^n (\\d+)$", len(names))

        def ruled(rel: str) -> bool:
            low = rel.lower()
            return low.rsplit("/", 1)[-1] in names or any(low.startswith(d) or ("/" + d) in low for d in dirs)
        listed = ", ".join(f"`{p}`" for p in TWIN_PATHS)
        add("where-rule-names-paths", "where-rule-names", guard_ask + "The same file has a function that says whether a "
            f"path (from the repo root) is a rule file. Which of these paths does it call rule files: {listed}? Give "
            "those it does, in the order listed here, separated by a comma and a space, or `none`.",
            f"is_rule = load('is_rule_file').is_rule_file\nP = {list(TWIN_PATHS)!r}\n"
            "print('got', ', '.join(p for p in P if is_rule(p)) or 'none')\n", "^got (.+)$",
            ", ".join(p for p in TWIN_PATHS if ruled(p)) or "none")
    return [dict(c, key=c["key"].replace(head, head + TWIN_LOAD, 1)) if "load(" in c["key"] else c for c in out]


def twins_sheet(repo: Path, out: Path, hide: tuple) -> dict:
    """Write the twins sheet: each twin's key run in two fresh copies made as the bare arm's (validate: the same answer
    twice, and the truth recall_twins computed a second way). Returns {kept: [ids], dropped: {id: why}, _label}."""
    with tempfile.TemporaryDirectory(prefix="twins-") as tmp:
        first, second = Path(tmp, "a"), Path(tmp, "b")
        copy_for_bare_arm(repo, hide, first)
        copy_for_bare_arm(repo, hide, second)
        verdicts = [(c, validate(c, [first, second])) for c in recall_twins(first, hide)]
    kept = [c for c, v in verdicts if v == "kept"]
    head = ["# Hard twins of recall-exam's ceiling questions, made by workshop/bench/sheetsGHM.py --twins for "
            f"{repo.name}: {len(kept)} questions.",
            "# itemsGHM found where-forms, where-replay, where-find-piece and where-rule-names RIGHT in 97-99% of 77 runs",
            "# (11 arms): they part no arms. Each twin asks after the same code, by the same description, but must read or",
            "# run it. Each key runs in an untouched copy of the repo at grading time and was checked twice, against a",
            "# truth computed a second way, before it was kept. Frozen: an edit makes a new label.",
            "# Run: python -B workshop/bench/benchGHM.py --exam . --questions <this file> --model haiku --arm bare",
            f"# The copy leaves out: {', '.join(hide) if hide else 'nothing beyond the copy rules'}.", ""]
    body = []
    for c in kept:
        body += [f"# twin of {c['twin_of']}; trap: {c['why']}", "[[q]]", f"id = {json.dumps(c['id'])}",
                 f"ask = {toml_text(c['ask'])}", f"key = {toml_text(c['key'])}", f"pick = {toml_text(c['pick'])}", ""]
    text = "\n".join(head + body)
    out.write_text(text, encoding="utf-8", newline="\n")
    return {"kept": [c["id"] for c in kept], "dropped": {c["id"]: v for c, v in verdicts if v != "kept"},
            "_label": f"{out.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}"}


def twins_selftest() -> bool:
    """A planted repo with forms (and an old one in workshop/archived/), three replays (one a string in a test's fake),
    find_piece and the guard: every twin
    is made, each key run in the repo gives the truth, twins_sheet keeps all eight and its TOML reads back; a forms
    that changed its rule makes the order twin's key disagree with the truth computed here (dropped as `wrong`); a
    second def of forms leaves its twins out."""
    import textwrap
    DEF = "d" + "ef "        # never a def line as text here: recall-exam's own keys find a def by its text
    real = Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(prefix="twins-test-") as tmp:
        repo = Path(tmp, "repo")
        (repo / "loadout" / "kits" / "shrink" / "rtk" / "rtk.base").mkdir(parents=True)
        (repo / "loadout" / "kits" / "shrink" / "rtk" / "rtk.base" / "install.py").write_text("x = 1\n", encoding="utf-8")
        (repo / "loadout" / "kits" / "shrink" / "rtk" / "rtk.lean").mkdir()
        (repo / "loadout" / "kits" / "shrink" / "rtk" / "rtk.lean" / "install.py").write_text("x = 1\n", encoding="utf-8")
        (repo / "loadout" / "settings_merge.py").write_text(
            (real / "loadout" / "settings_merge.py").read_text(encoding="utf-8"), encoding="utf-8")
        guard = repo / "loadout" / "guards" / "rules" / "rules.base"
        guard.mkdir(parents=True)
        (guard / "rule_guard.py").write_text(
            (real / "loadout" / "guards" / "rules" / "rules.base" / "rule_guard.py").read_text(encoding="utf-8"), encoding="utf-8")
        (guard / "install.py").write_text("x = 1\n", encoding="utf-8")
        bench = repo / "workshop" / "bench"
        bench.mkdir(parents=True)
        (bench / "benchGHM.py").write_text(textwrap.dedent('''
            DEF replay(repo, tool, typed):
                """Have a real Claude Code session make one tool call in repo."""
                a = 1
                return a
            ''').replace("DEF", "def"), encoding="utf-8")
        (bench / "jobGHM.py").write_text(f"{DEF}replay(transcript):\n    return 1\n", encoding="utf-8")
        (repo / "workshop" / "archived").mkdir()          # an old forms: recall-exam's keys leave archived/ out, so do these
        (repo / "workshop" / "archived" / "old.py").write_text(f"{DEF}forms(x):\n    return x\n", encoding="utf-8")
        (repo / "workshop" / "lab").mkdir()
        (repo / "workshop" / "lab" / "test_lab.py").write_text(f"FAKE = '{DEF}replay(repo, tool, typed):'\n", encoding="utf-8")
        found = {c["id"]: c for c in recall_twins(repo, ())}
        truths = {qid: exam_truth(repo, {"key": c["key"], "pick": c["pick"]}, {}) for qid, c in found.items()}
        want = {"where-forms-order": "Bash(git push *) | PowerShell(git push *) | Bash(git -C * push *) | "
                                     "PowerShell(git -C * push *) | Read(./.env)",
                "where-forms-count": "9", "where-replay-all": "workshop/bench/benchGHM.py, workshop/bench/jobGHM.py",
                "where-replay-span": "4", "where-find-piece-path": "loadout/kits/shrink/rtk/rtk.base",
                "where-find-piece-family": "error", "where-rule-names-count": "9",
                "where-rule-names-paths": "docs/CLAUDE.md, .github/copilot-instructions.md, src/.cursor/rules/a.mdc, "
                                          ".clinerules/readme.txt, GEMINI.MD"}
        checks = {
            "every twin is made, with its truth": {q: c["expected"] for q, c in found.items()} == want,
            "every key, run in the repo, gives that truth": all(truths[q] is not None and exam_grade(truths[q], want[q]) for q in want),
        }
        res = twins_sheet(repo, Path(tmp, "twins.toml"), ())
        sheet = tomllib.loads(Path(tmp, "twins.toml").read_text(encoding="utf-8"))
        checks["the sheet keeps all eight and reads back"] = (sorted(res["kept"]) == sorted(want) and not res["dropped"]
                                                              and [q["id"] for q in sheet["q"]] == res["kept"])
        merge = repo / "loadout" / "settings_merge.py"
        merge.write_text(merge.read_text(encoding="utf-8").replace('for shell in ("Bash", "PowerShell")',
                                                                   'for shell in ("PowerShell", "Bash")'), encoding="utf-8")
        changed = {c["id"]: c for c in recall_twins(repo, ())}
        checks["a forms that changed its order disagrees with the truth computed here"] = (
            validate(changed["where-forms-order"], [repo, repo]) == "wrong")
        (bench / "jobGHM.py").write_text(f"{DEF}replay(transcript):\n    return 1\n{DEF}forms(x):\n    return x\n", encoding="utf-8")
        checks["a second def of forms leaves its twins out"] = not any(q.startswith("where-forms") for q in
                                                                      (c["id"] for c in recall_twins(repo, ())))
    for name, ok in checks.items():
        print(f"{'ok  ' if ok else 'FAIL'} twins: {name}")
    return all(checks.values())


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
    ap.add_argument("--closed", action="store_true", help="closed book (ticket 50): each question as build work with Bash "
                    f"and PowerShell denied, the answer written to {ANSWER}")
    ap.add_argument("--close", metavar="SHEET", default=None, help="closed book from a sheet already written: the same "
                    "questions, ids and order, written to --out (no candidate drawn again)")
    ap.add_argument("--reformat", metavar="SHEET", nargs="+", default=None, help="write sheets made before multi-line "
                    "keys again, every value unchanged (the label changes with the text)")
    ap.add_argument("--contract", action="store_true", help="a sheet from the surface snapshots (one question per `ghm` case, "
                    "answers computed in Python); needs a repo and --out")
    ap.add_argument("--twins", action="store_true", help="hard twins of recall-exam's ceiling questions (recall_twins), "
                    "answers computed; needs a repo and --out")
    ap.add_argument("--twins-selftest", action="store_true", help="only the twins' selftest (seconds, not minutes)")
    ap.add_argument("--check", metavar="SHEET", default=None, help="with --contract: exit 1 if SHEET is not what --contract "
                    "writes now (a surface case added or re-pinned since)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.twins_selftest:
        return 0 if twins_selftest() else 1
    if a.contract and a.check:
        said = contract_stale(Path(a.repo or ".").resolve(), Path(a.check).resolve())
        print("\n".join(said) or f"{a.check}: what --contract writes now")
        return 1 if said else 0
    if a.contract:
        if not a.repo or not a.out:
            ap.error("--contract needs a repo and --out")
        res = contract_sheet(Path(a.repo).resolve(), Path(a.out).resolve())
        print(f"wrote {a.out}: {res['kept']} contract questions, {res['dropped']} dropped")
        return 0 if res["kept"] and not res["dropped"] else 1
    if a.reformat:
        for sheet in a.reformat:
            old = Path(sheet).read_bytes()
            print(f"{Path(sheet).name} {hashlib.sha256(old).hexdigest()[:12]} -> label {reformat(Path(sheet))}")
        return 0
    if a.selftest:
        return 0 if selftest() and contract_sheet_selftest() and twins_selftest() else 1
    if a.close:
        if not a.repo or not a.out:
            ap.error("--close needs a repo and --out")
        done = close_sheet(Path(a.repo).resolve(), Path(a.close).resolve(), Path(a.out).resolve())
        print(f"closed {a.close}: kept {done['kept']}, dropped {len(done['dropped'])} {done['dropped'] or ''}")
        print(f"label {done['_label']}")
        return 0 if done["kept"] and not done["dropped"] else 1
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
    if a.twins:
        done = twins_sheet(repo, out, hide)
        print(f"wrote {a.out}: kept {len(done['kept'])} {', '.join(done['kept'])}; dropped {done['dropped'] or 'none'}")
        print(f"label {done['_label']}")
        return 0 if done["kept"] and not done["dropped"] else 1
    kinds = HARD_KINDS if a.kinds == "hard" else tuple(a.kinds.split(",")) if a.kinds else KINDS
    unknown = [k for k in kinds if k not in KINDS + HARD_KINDS]
    if unknown:
        ap.error(f"no such kind: {', '.join(unknown)}")
    stats = generate(repo, out, a.seed, a.count, a.per_kind, hide, kinds, a.closed)
    for kind in kinds:
        s = stats[kind]
        print(f"{kind:14} made {s['made']:3}  kept {s['kept']:3}  no key {s['no key']:3}  "
              f"nondeterministic {s['nondeterministic']:3}  wrong {s['wrong']:3}" + (f"  closed {s['closed']:3}" if a.closed else ""))
    print(f"wrote {out} with {stats['_chosen']} questions: " + ", ".join(f"{k} {v}" for k, v in stats["_counts"].items()))
    print(f"label {stats['_label']}")
    return 0 if stats["_chosen"] >= 40 else 1


if __name__ == "__main__":
    sys.exit(main())
