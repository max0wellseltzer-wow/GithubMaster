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
"""
import argparse
import ast
import hashlib
import json
import random
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchGHM import COPY_SKIP, exam_grade, exam_truth  # noqa: E402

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


def candidates(root: Path, trees: list, hide: tuple, rng: random.Random, per_kind: int) -> list:
    """Every candidate question of every kind, with its truth computed here, sampled to `per_kind` a kind."""
    out = []
    functions, classes = defs(trees, (ast.FunctionDef, ast.AsyncFunctionDef)), defs(trees, ast.ClassDef)
    calls, imports = index(trees)

    def add(kind, ask, code, pick, expected):
        return {"kind": kind, "ask": ask, "key": key_of(HEAD.format(skip=COPY_SKIP, hide=hide) + code),
                "pick": pick, "expected": expected}

    pool: dict = {k: [] for k in KINDS}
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
                # found by its file name at grading time: presets move between use/, experiments/ and archive/ (ticket 27)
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
    for kind in KINDS:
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
        subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
    if (dest / ".git").is_dir() or not (dest / ".git").exists():
        subprocess.run(["git", "add", "-A"], cwd=dest, capture_output=True)
        subprocess.run(["git", "-c", "user.name=sheets", "-c", "user.email=sheets@localhost", "commit", "-q", "--no-verify",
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


def generate(repo: Path, out: Path, seed: int, count: int, per_kind: int, hide: tuple) -> dict:
    """Writes the sheet and returns the counts: per kind, what was made, kept, and why each dropped one went."""
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory(prefix="sheets-") as tmp:
        first, second = Path(tmp, "a"), Path(tmp, "b")
        copy_for_bare_arm(repo, hide, first)
        copy_for_bare_arm(repo, hide, second)
        cands = candidates(first, repo_files(first, hide), hide, rng, per_kind)
        stats = {k: {"made": 0, "kept": 0, "no key": 0, "nondeterministic": 0, "wrong": 0} for k in KINDS}
        kept: dict = {k: [] for k in KINDS}
        for cand in cands:
            verdict = validate(cand, [first, second])
            stats[cand["kind"]]["made"] += 1
            stats[cand["kind"]][verdict] += 1
            if verdict == "kept":
                kept[cand["kind"]].append(cand)
    for k in KINDS:
        kept[k].sort(key=lambda c: c["ask"])
        rng.shuffle(kept[k])
    chosen, index = [], 0
    while len(chosen) < count and any(kept.values()):          # round-robin over the kinds, so every kind is in
        kind = KINDS[index % len(KINDS)]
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
        "# Kinds: " + ", ".join(f"{k} {counts[k]}" for k in KINDS if k in counts) + ".",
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
        pieces = [f"fam.{chr(97 + j)}" for j in range(i % 3 + 1)] + [f"other.{i}"]
        (root / "loadout" / "presets" / f"p{i}.json").write_text(
            json.dumps({"name": f"preset-{i}", "pieces": pieces}), encoding="utf-8")
    kits = root / "loadout" / "kits" / "x"
    (kits / "fam.a").mkdir(parents=True)
    (kits / "fam.a" / "install.py").write_text(
        "import sys\nif '--selftest' in sys.argv:\n    print('fam.a selftest line one')\n    print('fam.a OK')\n", encoding="utf-8")
    (kits / "fam.roll").mkdir(parents=True)
    (kits / "fam.roll" / "install.py").write_text(
        "import random, sys\nif '--selftest' in sys.argv:\n    print('roll', random.random())\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)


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
        stats = generate(repo, one, 27, 40, 16, ())
        generate(repo, again, 27, 40, 16, ())
        generate(repo, other, 28, 40, 16, ())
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
                    ok_def &= truth is not None and f"def {name}(" in (copy / truth).read_text(encoding="utf-8") \
                        and sum(f"def {name}(" in p.read_text(encoding="utf-8") for p in copy.rglob("*.py")) == 1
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
    stats = generate(repo, out, a.seed, a.count, a.per_kind, hide)
    for kind in KINDS:
        s = stats[kind]
        print(f"{kind:14} made {s['made']:3}  kept {s['kept']:3}  no key {s['no key']:3}  "
              f"nondeterministic {s['nondeterministic']:3}  wrong {s['wrong']:3}")
    print(f"wrote {out} with {stats['_chosen']} questions: " + ", ".join(f"{k} {v}" for k, v in stats["_counts"].items()))
    print(f"label {stats['_label']}")
    return 0 if stats["_chosen"] >= 40 else 1


if __name__ == "__main__":
    sys.exit(main())
