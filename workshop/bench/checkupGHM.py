"""checkupGHM, GithubMaster's own checkup: the ways the doctor examines its parts and its whole (its last line counts
them). It changes nothing.

    python loadout/doctorGHM.py <GithubMaster>      runs these after the workspace checks
    python workshop/bench/checkupGHM.py                    only these; exit 1 if any fault

The bench proves pieces stack by installing them (minutes). This reads the repo as it stands (about two
seconds), so it can run at every session start. Each check is one function that returns its fault lines.
  Parts   compiles, loads, docstring, shape, stdlib, in place, worktree, wired, one name, protects, no cache, one limit,
          twice
  Whole   stacks, order, copies, map, proof, default, needs, incidents, kinds, readme, guards, checklist, root, text, backup,
          windows, win order, hooks, preflight, argv repo
  Words   paths, retired, tables, generated: what is written about the pieces is still true; figures: README's
          measured figures are the ones the bench rows give (readmeGHM)
  Homes   homes: each kind of record sits in its home under its name rule (workshop/maps/HOMES.txt)
  Wakes   moment: every piece has something that wakes it, or stands in the list of old sleepers (wakesGHM.py)
  Law     constitution: every article of CONSTITUTION.md is still held by the code it names
  Surface contract: CONTRACT.md has a row for every ghm command and every surface case, and each case its snapshot
What each one means is the docstring of its function.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True     # it loads the bench to compare stacks, and must leave no cache among the code
GM = Path(__file__).resolve().parents[2]
G = GM / "loadout"
sys.path.insert(0, str(G))
import applyGHM  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  a log keeps its name (usage.txt) and is a folder of rows (usage.d/)
KINDS = ("starts", "guards", "checks", "kits")
CODE = [p for root in (G, GM / "workshop" / "bench", GM / "workshop" / "vaults") for p in sorted(root.rglob("*.py"))
        if "skeleton" not in p.parts
        and not ("evals" in p.parts and "files" in p.parts)]   # a skill eval's sample project (evals/<case>/files/): not GHM code
def piece_dirs(kind: str) -> list[Path]:
    """A kind's piece folders: `<kind>/<thing>/<piece>`, or one group folder deeper (`kits/<group>/<thing>/<piece>`):
    a folder holding folders named for it (`deny/deny.base`) is a thing folder, and its pieces are those."""
    out = []
    for p in sorted(q for q in (G / kind).glob("*/*") if q.is_dir()):
        inner = [c for c in sorted(p.iterdir()) if c.is_dir() and c.name.split(".")[0].split("+")[0] == p.name]
        out += inner or [p]
    return out


PIECES = sorted(p for kind in KINDS for p in piece_dirs(kind))
HOOKS = sorted([p for piece in PIECES if (piece / "install.py").is_file() for p in piece.glob("*.py") if p.name != "install.py"]
               + [G / "guards" / "layout" / "guard.py"])       # the files installers copy into a workspace
SHORT = {piece.name for piece in PIECES}
TEXT = {p: p.read_text(encoding="utf-8", errors="replace") for p in CODE}
STACKS = {p.stem: [line.split()[0] for line in p.read_text(encoding="utf-8").splitlines()
                   if line.strip() and not line.startswith(("#", "stack "))] for p in sorted((G / "stacks").glob("*.txt"))}
rel = lambda path: path.relative_to(GM).as_posix()        # noqa: E731
ASKED = (("rev-parse", "--git-path", "hooks"), ("status", "--porcelain"), ("remote",),
         ("log", "--diff-filter=RD", "--name-status", "--format=", "-M"),     # every name git saw renamed or deleted
         ("ls-files", "-z"))                                                  # every path git tracks or has staged
RUNNING: dict = {}                 # git asked at the start, so its wait overlaps the reading (a git start costs up to 1 s here)


SUMMARY: dict = {}                 # each code file is parsed once, however many checks read it (summary)
DOCUMENTED = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def summarize(path: Path) -> dict:
    """What the checks read from one file's tree, in one walk and as plain data: a fork can send it back through a
    pipe, so the files are parsed side by side, where a tree could only be shared by being parsed before the forks."""
    found = {"doc": False, "docs": [], "spans": [], "imports": [], "pythons": [], "defined": [], "twice": []}
    for node in ast.walk(tree := ast.parse(TEXT[path])):
        if isinstance(node, DOCUMENTED):
            said = ast.get_docstring(node, clean=False)
            found["docs"].append(said or "")
            if said is not None:
                found["spans"].append((node.body[0].lineno, node.body[0].end_lineno))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found["defined"].append(node.name)
        elif isinstance(node, ast.Assign):
            found["defined"] += [t.id for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.Import):
            found["imports"] += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            found["imports"].append(node.module or "")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("python ") \
                and "$CLAUDE_PROJECT_DIR" in node.value:
            found["pythons"].append(node.value)
    found["doc"] = bool(ast.get_docstring(tree))
    for body in [tree.body] + [node.body for node in tree.body if isinstance(node, ast.ClassDef)]:
        seen: dict = {}
        for node in body:                       # a def under `if`/`try` is a choice between two, not a shadow
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.decorator_list:
                if node.name in seen:
                    found["twice"].append((node.name, seen[node.name], node.lineno))
                seen[node.name] = node.lineno
    return found


def summary(path: Path) -> dict:
    """One file's summary; a file that does not parse raises here, in the check that asked, as ast.parse does."""
    if path not in SUMMARY:
        SUMMARY[path] = summarize(path)
    return SUMMARY[path]


def summaries(paths: list) -> dict:
    """The summary of each file that parses, by its path; one that does not is left for the check that reads it to raise."""
    out = {}
    for path in paths:
        try:
            out[str(path)] = summary(path)
        except (SyntaxError, ValueError, RecursionError):
            pass                        # compiles reports it
    return out


def workers() -> int:
    """The processes the files are parsed in: one a CPU this process may use, at most 8."""
    return max(1, min(8, len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1))


def start(args: tuple) -> subprocess.Popen:
    return subprocess.Popen(["git", "-C", str(GM), *args], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")


def ask() -> None:
    """Start the git questions the checks ask, so git answers while the files are read. The doctor calls it first."""
    for args in ASKED:
        if args not in RUNNING:
            RUNNING[args] = start(args)


def git(*args: str) -> str:
    """git's answer in GithubMaster, from the process faults() started early when it did."""
    run = RUNNING.pop(args, None) or start(args)
    return run.communicate(timeout=300)[0]     # git answering a local question; one that waits fails loudly


def read(name: str) -> str:
    path = GM / name
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def compiles() -> list:
    """Every code file parses."""
    out = []
    for path in TEXT:
        try:
            summary(path)
        except SyntaxError as error:
            out.append(f"{rel(path)} line {error.lineno}: {error.msg}")
    return out


def load(path: Path):
    """A code file run as a module, by its path."""
    spec = importlib.util.spec_from_file_location("checkup_" + re.sub(r"\W", "_", path.parent.name + "_" + path.stem), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def loads() -> list:
    """Every installer loads, and the folder it puts on the path is the one that holds the library it imports. One
    that still looks where a file used to be is found here, before a workspace finds it."""
    sys.path.insert(0, str(G))
    import settings_merge  # noqa: F401    loaded once here; each installer must still point at it by its own path
    kept, out = list(sys.path), []
    for path in [p for p in TEXT if p.name == "install.py"]:
        sys.path[:] = [entry for entry in kept if Path(entry or ".").resolve() != G]
        try:
            module = load(path)
        except Exception as error:
            out.append(f"{rel(path)} cannot be loaded: {type(error).__name__}: {error}")
            continue
        if hasattr(module, "settings_merge") and not any((Path(entry) / "settings_merge.py").is_file() for entry in sys.path):
            out.append(f"{rel(path)} imports settings_merge from a folder that does not hold it")
    sys.path[:] = kept
    return out


def docstring() -> list:
    """Every code file says what it is in a docstring: that is its only documentation, and PIECES.md is built from it."""
    return [f"{rel(path)} has no docstring" for path in TEXT if not summary(path)["doc"]]


def shape() -> list:
    """A piece is <kind>/<thing>/<thing>.<variant>/, and a kit sits one folder deeper, in its group:
    kits/<group>/<thing>/<thing>.<variant>/ (the groups: README, "The kit groups")."""
    return [f"{rel(piece)} is not named {piece.parent.name}.<variant>" for piece in PIECES
            if not piece.name.startswith(piece.parent.name + ".")] + \
           [f"{rel(piece)} is a kit outside a group: move its folder into loadout/kits/<group>/ (README, The kit groups)"
            for piece in PIECES if piece.parents[1] == G / "kits" and (piece / "install.py").is_file()]


def twice() -> list:
    """No function is defined twice in one module or class body: the second silently replaces the first, so the
    first never runs (rtk_guard.py had two selftest()s; the start hook's half never ran until 2026-12-15)."""
    return [f"{rel(path)}:{second} defines {name}() again (first at line {first}): the first never runs"
            for path in CODE for name, first, second in summary(path)["twice"]]


def stdlib() -> list:
    """A hook runs as `python -S`, without installed packages: it may import only the standard library and its neighbours."""
    ours = {p.stem for p in CODE} | {"session_guard"}       # guard.py under the name it is installed as
    ours |= {"focus"}       # written beside the recall hooks by recall.focus/install.py from longrun's page: stdlib only (tiktoken is tried, not needed)
    ours |= {"hybrid"}      # apps/modular/hybrid.py, copied beside flow_guards.py by its install.py: stdlib only
    return [f"{rel(path)} imports {name}" for path in HOOKS for name in summary(path)["imports"]
            if name.split(".")[0] not in sys.stdlib_module_names and name.split(".")[0] not in ours]


def in_place() -> list:
    """A hook finds the repo root whether it was copied into .claude/hooks/ or runs where it lives, as GithubMaster runs it."""
    return [f"{rel(path)} takes the root from parents[2], so it only works once copied" for path in HOOKS
            if re.search(r"Path\(__file__\)\.resolve\(\)\.parents\[2\]", TEXT[path])]


PROJECT = {     # hook files that serve the repository and not one checkout of it, and why: these do not turn to a worktree
    "rtk_guard.py": "reads the permission rules in force, which are the main checkout's",
    "read_ledger.py": "keeps one file a session, named by its session_id, under the main checkout's .claude/ledger/: it judges no checkout",
    "stop_decider.py": "keeps one flag a session, named by its session_id, under the main checkout's .claude/ledger/: it judges no checkout",
    "subagent_start.py": "runs the main checkout's SessionStart hooks and hands each the event, so each turns for itself",
    "forced_rules.py": "prints the repo's forced languages (.claude/forced/), which are the owner's and the same in every checkout",
    "graph_repos.py": "keeps one graph across repos, named for the main checkout",
    "changed_tests.py": "is no hook: a check line the gate runs with cwd at the checkout the gate turned to, and its root is git's toplevel of cwd",
    "herdr_guard.py": "judges a command by the folder the event names against every checkout of the repository, "
                      "which it asks git for (checkouts()): it turns its own way, for the root and all its worktrees at once",
}


def worktree() -> list:
    """A hook that judges or reads the workspace turns to the git worktree a session works in. There Claude Code runs
    the main checkout's hooks and names the worktree only in the event (`cwd`), so a hook that goes by where its own
    file is judges the main checkout: on 2026-11-17 new files were refused, twins and a protected file let through,
    and sessions sent back for another's work. The bench proves each hook by asking it (benchGHM.py --worktree);
    this reads the files, so a new hook is caught at the next session start."""
    return [f"{rel(path)} goes by where its own file is and never turns to a session's git worktree (or it belongs in PROJECT, with why)"
            for path in HOOKS if re.search(r"^ROOT = ", TEXT[path], re.M) and path.name not in PROJECT
            and '/ "worktrees").glob("*/gitdir")' not in TEXT[path] and ".aim(" not in TEXT[path]]


def wired() -> list:
    """Every hook file a piece ships is named by an installer of its own thing: a file nothing installs is dead weight."""
    out = []
    for path in HOOKS:
        thing = path.parent if path.name == "guard.py" else path.parent.parent
        named = re.compile(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])")     # rule_guard is not guard
        if not any(named.search(TEXT[installer]) for installer in thing.rglob("install.py")):
            out.append(f"{rel(path)} is named by no installer under {rel(thing)}")
    return out


def one_name() -> list:
    """No two hook files share a name: both would be copied to the same .claude/hooks/<name>."""
    names = [path.name for path in HOOKS]
    return sorted({f"{name} is shipped by more than one piece" for name in names if names.count(name) > 1})


def protects() -> list:
    """An installer that keeps a list in config/ denies sessions the Edit and the Write of it."""
    return [f"{rel(path)} writes a config list and does not deny its Edit and Write" for path, text in TEXT.items()
            if re.search(r'^FILE = "config/', text, re.M) and not ("Edit({FILE})" in text and "Write({FILE})" in text)]


def no_cache() -> list:
    """Every hook command runs python with -B, so no __pycache__ is left in a workspace."""
    out = []
    for path in [path for path, text in TEXT.items() if "$CLAUDE_PROJECT_DIR" in text]:   # no other file can hold one
        for value in summary(path)["pythons"]:
            if not re.match(r"python (-S )?-B ", value):
                out.append(f"{rel(path)}: `{value[:50]}` has no -B")
    return out


def leaks() -> list:
    """No cache or build leftover sits in a folder copied as a template (skeleton/, templates/): the copier reads
    every file as text, and a .pyc there crashed the project start on 2026-12-15."""
    sys.path.insert(0, str(G))
    import fleetGHM
    return [f"{path}: a cache in a template folder; delete it" for path in fleetGHM.leaks(GM)]


def one_limit() -> list:
    """Every time limit written into a hook is the one number, settings_merge.LIMIT."""
    merge = G / "settings_merge.py"     # the one file that holds the number, and its table
    limit = int(re.search(r"^LIMIT, LIMITS = (\d+)", TEXT[merge], re.M).group(1))
    return [f"{rel(path)} writes a hook time limit of {found}, not {limit}" for path, text in TEXT.items()
            for found in re.findall(r'"timeout":\s*(\d+)', text) if int(found) != limit and path != merge]


def stacks() -> list:
    """Every line of every stack file names a piece that exists, once."""
    return [f"stack {name}: {piece} " + ("is listed twice" if pieces.count(piece) > 1 else "is not a piece")
            for name, pieces in STACKS.items() for piece in dict.fromkeys(pieces)
            if pieces.count(piece) > 1 or not (G / piece / "install.py").is_file()]


def order() -> list:
    """In every stack file a piece comes after the piece it refuses to go without."""
    out = []
    for name, pieces in STACKS.items():
        for at, piece in enumerate(pieces):
            for need in applyGHM.needed(piece):          # read the way the plan reads it, so the two cannot disagree
                inside = "stack " in (G / "stacks" / f"{name}.txt").read_text(encoding="utf-8")
                if need in SHORT and not inside and not any(short.rsplit("/", 1)[-1].startswith(need) for short in pieces[:at]):
                    out.append(f"stack {name}: {piece} comes before {need}, which it needs")
    return out


def copies() -> list:
    """A stack file copied out of the bench (Max, 2026-11-17: copy, not move) still holds the pieces the bench measures."""
    bench = load(GM / "workshop/bench/benchGHM.py")
    return [f"stack {name}.txt and the bench's \"{name}\" no longer hold the same pieces" for name in STACKS
            if name in bench.STACKS and [p for p in bench.STACKS[name] if p not in bench.STARTS] != bench.STACKS.get("stack " + name)]


def installed() -> list:
    """GithubMaster's own .claude/hooks and .claude/bin hold installed copies of loadout code: one that differs from
    its only source is a piece this repo runs unlike it was built, and the next preset apply rewrites it, so every
    session finds a tracked file changed. Twice refreshed by hand (2026-11-30, 2026-12-02) before this check.
    GithubMaster only: another checkout's copies (brain beside it) are that checkout's to judge, with
    `ghm upstream` run from there, which reads its kept-local rulings (2026-12-31: a fault here once sent a
    GithubMaster session to copy a file over in brain, and the copy dropped one of Max's rulings)."""
    sources: dict = {}
    for path in CODE:
        if path.is_relative_to(G):
            sources.setdefault(path.name, []).append(path)
    return [f"{name} differs from {rel(sources[Path(name).name][0])}: copy it over (an apply of the preset does)"
            for name in git("ls-files", ".claude/hooks", ".claude/bin").splitlines()
            if name.endswith(".py") and len(sources.get(Path(name).name, [])) == 1 and (GM / name).is_file()
            and (GM / name).read_bytes() != sources[Path(name).name][0].read_bytes()]


DRIVE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")


def drive_letters(raw: str, name: str = ".mcp.json") -> list:
    """A path that starts with a drive letter (C:\\...) in a file every checkout reads runs on one PC only: on any
    other PC or in the cloud that MCP server does not start, and nothing says why."""
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        return []                       # text() says the JSON does not parse
    found, todo = [], [data]
    while todo:
        item = todo.pop()
        todo += list(item.values()) if isinstance(item, dict) else item if isinstance(item, list) else []
        found += [item] if isinstance(item, str) and DRIVE.search(item) else []
    return [f"{name} names a drive-letter path ({value[:60]}): it starts on one PC only; use a path in the repo" for value in sorted(set(found))]


def drive_letters_selftest() -> bool:
    """A drive-letter path anywhere in .mcp.json is a fault, a repo-relative path or a URL is none."""
    good = '{"mcpServers": {"g": {"command": "python", "args": ["tools/g.py", "https://x.io/a"]}}}'
    bad = '{"mcpServers": {"g": {"command": "C:\\\\Python\\\\python.exe", "args": ["d:/brain/x.py"]}}}'
    return (drive_letters(good) == [] and len(drive_letters(bad)) == 2 and drive_letters("{") == [])


def hooklogs() -> list:
    """A file a hook writes on every run (sweep.hookfiles' rule: .claude/error-atlas.jsonl, prompts.log, *-state.json)
    tracked in git keeps the tree dirty, and every Stop check sends the session back for it. .claude/error-atlas.jsonl
    was, until Max had it untracked on 2026-12-13: keep it out of the index and in .gitignore."""
    sweep = load(GM / "loadout/checks/sweep/sweep.hookfiles/sweep_hookfiles.py")
    return [f"{name} is a hook's log and is tracked: `git rm --cached {name}` and add it to .gitignore"
            for name in git("ls-files", ".claude").splitlines()
            if name.count("/") == 1 and sweep.hookfile(name.split("/", 1)[1])]


def native_prompt(py: str | None = None, hpp: str | None = None) -> list:
    """The native port (plugins/native/hookkit.hpp) knows the same machine-delivered tags and heads as hookkit.py's
    from_person: a tag added on one side only makes a native hook read another session's words as the owner's."""
    py = read("loadout/kits/hookkit.py") if py is None else py
    hpp = read("loadout/plugins/native/hookkit.hpp") if hpp is None else hpp
    out = []
    for name, py_name in (("tags", "MACHINE_TAGS"), ("heads", "MACHINE_HEADS")):
        ours = re.search(py_name + r" = \(([^)]*)\)", py)
        theirs = re.search(r"static const char\* " + name + r"\[\] = \{([^}]*)\}", hpp)
        if not ours or not theirs:
            out.append(f"hookkit.py's {py_name} or hookkit.hpp's {name}[] is not found: the port cannot be compared")
            continue
        a, b = set(re.findall(r'"([^"]+)"', ours.group(1))), set(re.findall(r'"([^"]+)"', theirs.group(1)))
        out += [f"hookkit.py's {py_name} has {x!r} and hookkit.hpp's {name}[] does not" for x in sorted(a - b)]
        out += [f"hookkit.hpp's {name}[] has {x!r} and hookkit.py's {py_name} does not" for x in sorted(b - a)]
    return out


def map_() -> list:
    """workshop/maps/PIECES.md lists exactly the pieces on disk. The page is not committed (it conflicted at every
    merge of parallel branches): the checkup writes it first (`build_map`), so this proves the generator still finds
    every piece and lists nothing that is gone."""
    listed = set(re.findall(r"^\| `([^`]+)` \|", read("workshop/maps/PIECES.md"), re.M))
    have = {p.relative_to(G).as_posix() for p in PIECES if (p / "install.py").is_file() or p.parts[-3] == "starts"}
    return [f"{piece} is on disk and not in PIECES.md: run python workshop/bench/benchGHM.py --map" for piece in sorted(have - listed)] + \
           [f"{piece} is in PIECES.md and not on disk: run python workshop/bench/benchGHM.py --map" for piece in sorted(listed - have)]


def held_pieces(name: str) -> list:
    """The pieces cell the bench writes for a stack file today: applyGHM.read_stack, as the bench reads it (an included
    `stack X` line opened up, a piece's arguments left off), each piece by the last part of its path."""
    return [piece.rsplit("/", 1)[-1] for piece, _ in applyGHM.read_stack(name)]


def proof(page: str | None = None, held: dict | None = None) -> list:
    """workshop/bench/STACKS.md proves every stack file as it stands: each has a row, the row lists the pieces the
    file holds today in the file's order, and nothing in its stacks or selftests failed. A row for other pieces
    proves another stack: until 2026-12-26 only the name was looked for, five stack files had changed since their
    rows were made, and a row pasted under a new name passed. A stack has one row: the bench writes over the first,
    so a second is nobody's proof. A row typed by hand with the right pieces still passes: only the bench can say a
    stack holds."""
    page = read("workshop/bench/STACKS.md") if page is None else page
    proven = page.split("## Every pair")[0]
    found = re.findall(r"^\| \*\*stack ([^*|]+)\*\* \| ([^|]*?) \|", proven, re.M)
    rows, named = dict(found[::-1]), [name for name, _ in found]                                   # a stack's first row
    out = [f"stack {name} has {named.count(name)} rows in STACKS.md: the bench writes over the first; take the other out"
           for name in dict.fromkeys(named) if named.count(name) > 1]
    for name in [n for n in STACKS if n != "project"] if held is None else held:
        try:
            pieces = held_pieces(name) if held is None else held[name]
        except SystemExit as why:           # read_stack refuses a file it cannot read; stacks() names a line that is no piece
            out.append(f"stack {name} cannot be read: {str(why)[:90]}")
            continue
        row = rows[name].split(" + ") if name in rows else None
        if row is None:
            out.append(f"stack {name} has no row in STACKS.md: run the bench")
        elif row != pieces:
            more, gone = [p for p in pieces if p not in row], [p for p in row if p not in pieces]
            what = "; ".join(f"{where}: {', '.join(names)}" for where, names in (("in the file, not in the row", more),
                                                                                  ("in the row, not in the file", gone)) if names)
            out.append(f"stack {name} is not the stack its row in STACKS.md proved ({what or 'the same pieces, another order or count'}): "
                       f"run python workshop/bench/benchGHM.py --stacks --only {name}")
    return out + [f"STACKS.md records a failure: {line[:90]}" for line in proven.splitlines() if "✗" in line]


def proof_selftest() -> bool:
    """A row that lists its file's pieces passes. Named, each by its stack: a row copied from another stack (the ghost:
    a stack nobody benched), the same pieces in another order, a piece listed twice, a stack whose only row is below
    the proven part, a second row under the true one, and a row with a cross."""
    row = "| **stack {}** | {} | ✓ | 2 | 0 bytes (~0 tokens) |".format
    page = "\n".join(["## Stacks proven and measured", row("good", "one.a + two.b"), row("ghost", "one.a + old.c"),
                      row("turned", "two.b + one.a"), row("double", "one.a + two.b + one.a"), "## Every pair", row("late", "nine.z")])
    held = {name: ["one.a", "two.b"] for name in ("good", "ghost", "turned", "double")} | {"late": ["nine.z"]}
    said = proof(page, held)
    second = page.replace(row("good", "one.a + two.b"), row("good", "one.a + two.b") + "\n" + row("good", "one.a + old.c"), 1)
    return (proof(page, {"good": held["good"]}) == [] and len(said) == 4
            and said[0].startswith("stack ghost is not the stack its row in STACKS.md proved (in the file, not in the row: two.b; "
                                   "in the row, not in the file: old.c)") and said[0].endswith("--stacks --only ghost")
            and all(f"stack {name} is not" in line and "(the same pieces, another order or count)" in line
                    for name, line in zip(("turned", "double"), said[1:3]))
            and said[3] == "stack late has no row in STACKS.md: run the bench"
            and proof(second, {"good": held["good"]}) == ["stack good has 2 rows in STACKS.md: the bench writes over the first; "
                                                           "take the other out"]
            and [line[:28] for line in proof(page.replace("✓", "✗ needs-rtk at one.a", 1), {"good": held["good"]})]
            == ["STACKS.md records a failure:"])


def default() -> list:
    """The preset every session gets (everywhereGHM's DEFAULT) beats bare on the bench's own rows: 6+ runs beside bare,
    cheaper, RIGHT share no more than a point under (soupGHM.proven). A default is a claim; rows back it or it is not one."""
    sys.path.insert(0, str(GM / "workshop" / "bench"))
    import soupGHM
    name = soupGHM.everywhere_default()
    ok, m = soupGHM.proven(name)
    return [] if ok else [f"the default preset {name or '(none)'} is not proven by bench rows {m}: bench it beside bare "
                          f"(soupGHM.py proven {name})"]


def needs() -> list:
    """Every preset in use/ and in experiments/soup/ (the default's folder) lists each piece's "refuses to go without"
    (PIECES.md) before it: a preset that misses one stops at apply (helix, 2026-12-13: packet.handbrief without
    packet.state), and the bench round it was in ran nothing."""
    sys.path.insert(0, str(GM / "workshop" / "bench"))
    import soupGHM
    need, out = soupGHM.needs(), []
    for path in sorted([*(G / "presets" / "use").glob("*.json"), *(G / "presets" / "experiments" / "soup").glob("*.json")]):
        got = [str(spec).split()[0] for spec in json.loads(path.read_text(encoding="utf-8")).get("pieces") or []]
        out += [f"preset {path.stem}: {piece} refuses to go without {req}, which is not listed before it"
                for i, piece in enumerate(got) for req in sorted(need.get(piece, ()))
                if not any(h == req or h.split("+")[0] == req for h in got[:i])]
    return out


def incidents() -> list:
    """Every real mistake in incidents.txt was replayed, and none is open."""
    cases = [line for line in read("workshop/bench/incidents.txt").splitlines() if line.strip() and line[0] != "#"]
    rows = [line for line in read("workshop/bench/INCIDENTS.md").splitlines() if line.startswith(("| ✓", "| ✗"))]
    return ([f"{len(cases)} incidents are written down and {len(rows)} were replayed: run the bench with --incidents"]
            if len(cases) != len(rows) else []) + [f"an incident is open: {row[:90]}" for row in rows if "OPEN" in row]


def kinds() -> list:
    """README's table of kinds names exactly the folders of loadout/, each once."""
    rows = re.findall(r"^\| `(\w+)/` \|", read("README.md"), re.M)
    named = set(rows)
    have = {p.name for p in G.iterdir() if p.is_dir() and p.name != "__pycache__"}   # Python's own cache, git-ignored: not a kind
    return [f"loadout/{name}/ is not in README's kinds" for name in sorted(have - named)] + \
           [f"README's kinds has {rows.count(name)} rows for {name}/" for name in sorted(named) if rows.count(name) > 1] + \
           [f"README names the kind {name}/, which is not a folder" for name in sorted(named & set(KINDS + ("stacks", "practices")) - have)]


# The top folders a README path is looked for under. install, apps and cloud-environment came in on 2026-12-26: README
# names `install/README.md` and `apps/README.md`, and a path under them that was not there passed. memory/ and
# handoffs/ stay out: README names no path under them, and `memory/` is also a workspace's folder (ELSEWHERE).
README_TOPS = ("loadout", "workshop", ".githooks", ".claude", "install", "apps", "cloud-environment")


def readme(text: str | None = None) -> list:
    """Every file or folder README names in backticks, under a folder of README_TOPS or a kind, is there."""
    out = []
    for name in sorted(set(re.findall(r"`([\w.+/-]+)`", read("README.md") if text is None else text))):
        top = name.split("/")[0]
        # a config/ path is left out: README names lists that live in a workspace, not here
        path = GM / name if top in README_TOPS else G / name if top in KINDS + ("stacks",) else None
        if path and "/" in name and not path.exists():
            out.append(f"README names {name}, which is not there")
    return out


def readme_selftest() -> bool:
    """A path that is not there is named under every top folder README writes paths in; one that is there, a config/
    path and a bare word are not."""
    said = readme("See `install/no-such-installer.sh`, `apps/ghost-app/README.md`, `cloud-environment/no-such.json`, "
                  "`loadout/no-such-thing.py`, `guards/no-such-guard`; and `install/README.md`, `loadout/applyGHM.py`, "
                  "`config/no-such-list.txt`, `no-such-word`.")
    return said == [f"README names {name}, which is not there" for name in (
        "apps/ghost-app/README.md", "cloud-environment/no-such.json", "guards/no-such-guard", "install/no-such-installer.sh",
        "loadout/no-such-thing.py")]


# The README figures readmeGHM cannot pick rows for, each (preset, figure). Until 2027-01-01 two "sonnet edit" figures that
# named no sheet, so the one set of rows that fits was found by elimination, not by name; README names their task now. Each entry excuses one such
# figure and no other: a figure changed by hand passed as a CANNOT when one naming word was dropped with it (2026-12-26).
UNCHECKED: tuple = ()


def figures(page: Path | None = None, usage: Path | None = None, unchecked: tuple = UNCHECKED) -> list:
    """README's preset figures and stated right counts are the ones the bench rows give: each line of
    readmeGHM.differs (a figure more than 2 points off its rows, a right count the rows do not show). Ticket 46's
    next decider, held here since 2026-12-26: two README figures changed by hand had passed every proof (the
    goal-line sentence changed with them is still read by nothing). A figure or right count the tool cannot pick
    rows for (a CANNOT) is a fault too, unless UNCHECKED lists it; so is an entry of UNCHECKED that README no
    longer states (`python -B workshop/bench/readmeGHM.py` shows why a figure cannot be checked)."""
    tool = load(GM / "workshop/bench/readmeGHM.py")
    results = tool.audit(page or GM / "README.md", usage or GM / "workshop/bench/usage.txt")
    out, left = tool.differs(results), list(unchecked)
    for r in results:
        c, right = r["claim"], r.get("right") or {}
        if "CANNOT" not in (r["verdict"], right.get("verdict")):
            continue
        if (c["preset"], c["figure"]) in left:
            left.remove((c["preset"], c["figure"]))
        else:
            why = "; ".join(r["why"]) if r["verdict"] == "CANNOT" else right["text"]     # the figure fits: its count cannot be counted
            out.append(f"README line {c['line']}: {c['preset']} {c['figure']:+g}%: cannot be checked ({why[:150]}): "
                       "write the model, task, other arm and runs as the rows have them")
    return out + [f"UNCHECKED in checkupGHM.py lists {preset} {figure:+g}%, and README states no such unchecked figure now: "
                  "take the entry out" for preset, figure in left]


def figures_selftest() -> bool:
    """A README row whose figure the rows give is no fault, and one the rows give otherwise is named with both
    figures. One the tool cannot check is a fault unless the list excuses it; an entry excuses one row, not two; an
    entry README has no row for is named; and a right count no set of runs can show is a fault under a figure that fits."""
    import tempfile
    rows = [{"arm": arm, "sheet": "wide-exam.toml aaa", "model": "sonnet", "t": f"2026-11-28T1{i}:00:00", "verdict": "RIGHT",
             "cost_list_usd": cost} for arm, cost in (("p-true", 0.5), ("p-false", 0.5), ("p-count", 0.5), ("bare", 1.0))
            for i in range(3)]
    table = ("# x\n\n| Situation | Preset | Why |\n|---|---|---|\n"
             "| a | `p-true` | -50% against bare (wide task, sonnet, 3 runs each; 2026-11-28) |\n"
             "| b | `p-false` | -80% against bare (wide task, sonnet, 3 runs each; 2026-11-28) |\n"
             "| c | `p-none` | -30% against bare (wide task, sonnet, 3 runs each; 2026-11-28) |\n"
             "| d | `p-none` | -30% against bare (wide task, sonnet, 3 runs each; 2026-11-28) |\n"
             "| e | `p-count` | -50% against bare (wide task, sonnet, 3 runs each, 7/7 right; 2026-11-28) |\n")
    with tempfile.TemporaryDirectory() as tmp:
        page, usage = Path(tmp) / "README.md", Path(tmp) / "usage.txt"
        page.write_text(table, encoding="utf-8")
        usage.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        bare, listed = figures(page, usage, ()), figures(page, usage, (("p-none", -30), ("p-gone", -10)))
    wrong = "README line 6: p-false -80% vs bare: the rows give -50% (wide-exam.toml aaa, sonnet, 3 v 3 runs)"
    cannot = "README line {}: {}%: cannot be checked ({}".format
    return (len(bare) == 4 and bare[0] == wrong and bare[1].startswith(cannot(7, "p-none -30", "no rows: "))
            and bare[2].startswith(cannot(8, "p-none -30", "no rows: "))
            and bare[3].startswith(cannot(9, "p-count -50", "README states 7/7 right; no set of runs is 7 runs"))
            and len(listed) == 4 and listed[0] == wrong and listed[1] == bare[2] and listed[2] == bare[3]
            and listed[3].startswith("UNCHECKED in checkupGHM.py lists p-gone -10%, and README states no such unchecked figure"))


def guards() -> list:
    """GithubMaster still guards itself: its protected files are denied to sessions, and git runs the gate before a commit."""
    deny = json.loads(read(".claude/settings.json") or "{}").get("permissions", {}).get("deny", [])
    out = [f"{tool}({name}) is no longer denied" for name in ("config/checks.txt", "config/twins-allowed.txt",
           ".githooks/pre-commit", ".claude/settings.json", ".mcp.json") for tool in ("Edit", "Write") if f"{tool}({name})" not in deny]
    hooks = git(*ASKED[0]).strip()
    return out + ([] if (GM / hooks / "pre-commit").is_file() else [f"git runs its hooks from {hooks}, and there is no pre-commit there"])


def checklist() -> list:
    """Every file a line of config/checks.txt runs is there."""
    return [f"config/checks.txt runs {name}, which is not there" for line in read("config/checks.txt").splitlines()
            if line.strip() and not line.startswith("#") for name in re.findall(r"[\w./+-]+\.py", line) if not (GM / name).is_file()]


WINDOWS_MAX = 200   # Windows refuses a path past 260 characters; the deepest place Max's PC holds this repo, a
                    # worktree (C:\Users\Max\GithubMaster\.claude\worktrees\<name>\), takes about 55 of them


def windows() -> list:
    """Every file's path in the repo fits Windows: git for Windows cannot check out a longer one (CI 2026-12-04:
    "Filename too long" on loadout/skills eval graders, 181 characters plus a temp folder)."""
    listed = subprocess.run(["git", "-C", str(GM), "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8")
    names = listed.stdout.split("\0") if listed.returncode == 0 else [
        p.relative_to(GM).as_posix() for p in GM.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [f"{name} is {len(name)} characters long; this repo keeps them to {WINDOWS_MAX} or fewer, so a Windows clone stays under its 260"
            for name in names if len(name) > WINDOWS_MAX]


def root() -> list:
    """Nothing lies at the root that git neither tracks nor ignores. A __pycache__ folder is not looked for: .gitignore
    keeps it out of git, and no_cache() holds every hook to -B. Until 2026-12-13 one was a fault here, so a session
    that ran any tool without -B (an audit, a test) turned the checkup red with nothing wrong in the repo."""
    status = git(*ASKED[1])
    return [f"{line[3:]} is at the root, untracked and not ignored" for line in status.splitlines()
            if line.startswith("??") and "/" not in line[3:].rstrip("/")]


HOOK_PATH = re.compile(r'"\$CLAUDE_PROJECT_DIR/([^"]+)"')


def tracked(root: Path) -> set | None:
    """The files git tracks under root, or None where git cannot say (no git, not a repo)."""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return set(out.stdout.split("\0")) - {""} if out.returncode == 0 else None


def hook_paths(settings: str, root: Path = GM, known: set | None = None, more: tuple = ()) -> list:
    """Every "$CLAUDE_PROJECT_DIR/..." a hook command quotes names a file that exists. An argument inside the quotes
    ("$CLAUDE_PROJECT_DIR/.claude/hooks/skill_cue.py prompt") names no file: python exits 2, and exit 2 from a
    UserPromptSubmit or PreToolUse hook blocks the prompt or the tool (2026-12-05: three skill_cue hooks did this)."""
    try:
        hooks = json.loads(settings).get("hooks", {})
    except ValueError as err:
        return [f".claude/settings.json does not parse: {err}"]
    commands = [hook.get("command", "") for groups in hooks.values() for group in groups for hook in group.get("hooks", [])]
    commands += list(more)       # the commands switchboard slots and startpack.txt lines run: no part of settings.json
    # On disk is not enough: a hook file this clone has and git does not (a local apply's .git/info/exclude hides it)
    # is missing in every other clone. 2026-12-12: CI's checkup found 8 such hooks after the local one passed.
    return [f"a hook runs {command!r}, but {name} is no file" if not (root / name).is_file() else
            f"a hook runs {command!r}, but {name} is not in git (other clones lack it: git add -f it)"
            for command in commands for name in HOOK_PATH.findall(command)
            if not (root / name).is_file() or (known is not None and name not in known)]


def hooks(root: Path = GM) -> list:
    """hook_paths over every hook the checkout runs: settings.json, and the switchboard slots and startpack.txt lines
    its two runner lines run (2026-12-18: with the hooks in slots, a slot naming a missing file passed)."""
    path = root / ".claude" / "settings.json"
    sys.path[:0] = [p for p in [str(GM / "loadout" / "kits")] if p not in sys.path]
    import hookkit
    more = tuple(row["command"] for row in hookkit.hooks_in_force(root) if row["source"] in ("switchboard.json", "startpack.txt"))
    return hook_paths(path.read_text(encoding="utf-8") if path.is_file() else "{}", root, tracked(root), more)


def hooks_selftest() -> bool:
    good = '{"hooks": {"Stop": [{"hooks": [{"command": "python \\"$CLAUDE_PROJECT_DIR/README.md\\" x"}]}]}}'
    bad = good.replace('README.md\\" x', 'README.md x\\"')
    untracked = hook_paths(good, GM, {"CONTRACT.md"})
    return (hook_paths(good) == [] and len(hook_paths(bad)) == 1 and hook_paths("{") != []
            and len(untracked) == 1 and "not in git" in untracked[0] and hook_paths(good, GM, {"README.md"}) == [])


def preflight() -> list:
    """Every hook in .claude/settings.json passes hook-preflight's static checks (.claude/skills/hook-preflight): its
    interpreter is on PATH, its matcher is a regex, the scripts it names exist. A FAIL there is a hook that errors on
    every call, or with onFailure: block, blocks every matching tool. Static only (--no-run): no hook is executed.
    An interpreter missing from PATH is the machine's state, not the repo's (CI has no rtk; a session that installed
    rtk.base has it), so that one FAIL is left to the doctor on the machine and not counted here."""
    tool = GM / ".claude" / "skills" / "hook-preflight" / "hook_preflight.py"
    settings = GM / ".claude" / "settings.json"
    if not (tool.is_file() and settings.is_file()):
        return []
    spec = importlib.util.spec_from_file_location("hook_preflight", tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [f".claude/settings.json: {text}" for level, text in module.preflight(settings, GM, run=False) if level == "FAIL" and not machine_only(text)]


def machine_only(text: str) -> bool:
    """A preflight FAIL that says only that a hook's interpreter is not on this machine's PATH."""
    return re.search(r"interpreter '[^']+' is not on PATH", text) is not None



def machine_only_selftest() -> bool:
    """A hook whose interpreter this machine lacks is not a repo fault; a missing script or a bad matcher still is."""
    return (machine_only("PreToolUse[Bash] rtk hook claude: interpreter 'rtk' is not on PATH; the hook would error on every call")
            and not machine_only("PreToolUse[Bash] python x.py: script x.py does not exist")
            and not machine_only("PreToolUse[Bas(h] matcher is not a regex"))

def argv_repo_lines(source: str) -> list:
    """The lines where an installer's code reads `sys.argv[1]` itself (not a slice, not inside a string)."""
    return sorted({node.lineno for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Subscript)
                   and ast.unparse(node.value) == "sys.argv" and isinstance(node.slice, ast.Constant) and node.slice.value == 1})


def argv_repo() -> list:
    """Every install.py takes its repo through settings_merge.repo_arg, never `sys.argv[1]` read by hand: that one
    took no argument for an IndexError, `--help` for a folder, and a mistyped path for a repo to write into
    (2026-12-13: eleven installers still did; all now go through repo_arg)."""
    return [f"{rel(path)}:{line} reads sys.argv[1]: take the repo with settings_merge.repo_arg(sys.argv[1:], __doc__)"
            for path in TEXT if path.name == "install.py" for line in argv_repo_lines(TEXT[path])]


def argv_repo_selftest() -> bool:
    return (argv_repo_lines("import sys\ninstall(Path(sys.argv[1]))\nrun(['x', sys.argv[1], '--fix'])\n") == [2, 3]
            and argv_repo_lines("import sys\nrepo_arg(sys.argv[1:], __doc__)\ns = 'p=sys.argv[1]'\nsys.argv[2]\n") == [])


WIN_BAD = re.compile(r'[:*?"<>|\\\x00-\x1f]')
WIN_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10))}


def windows_unsafe(paths) -> list:
    """Paths a Windows checkout cannot write: a name with : * ? " < > | \\ or a control byte, a name ending in a dot or
    space, a reserved device name (CON, NUL, COM1...). One such path fails actions/checkout on windows-latest before any
    test runs (2026-12-04: a grader named '05-the-reply-writes-nothing:-no-file-in.md' broke every Windows job of its branch)."""
    out = []
    for path in paths:
        for seg in path.split("/"):
            if WIN_BAD.search(seg) or seg.endswith((".", " ")) or seg.split(".")[0].upper() in WIN_RESERVED:
                out.append(f"{path} cannot be checked out on Windows ({seg!r})")
                break
    return out


def windows_selftest() -> bool:
    return (windows_unsafe(["a/b.md", "a.b/c d.txt", "console.py"]) == []
            and len(windows_unsafe(["x/05-nothing:-no-file.md", "aux.txt", "dir./f", "a/b?.md", "COM3"])) == 5)


# Windows compares paths without case (PureWindowsPath sorts lower-cased parts), Linux and macOS by the bytes, so a
# sorted(folder.iterdir()) written into a page reads as stale on one of them: the layout guard's home index listed
# SPARK.md first on Linux and last on Windows, and every Windows CI job failed (2026-12-13). win_order runs each
# generator's check with Path ordered as Windows orders it, so the class shows on Linux before Windows CI meets it.
WIN_ORDER = ("import pathlib, runpy, sys\n"
             "key = lambda p: p.as_posix().lower().split('/')\n"
             "for op in ('__lt__', '__le__', '__gt__', '__ge__'):\n"
             "    setattr(pathlib.PurePath, op, (lambda cmp: lambda a, b: cmp(key(a), key(b))"
             " if isinstance(b, pathlib.PurePath) else NotImplemented)(getattr(list, op)))\n"
             "sys.argv = sys.argv[1:]\n"
             "sys.path.insert(0, str(pathlib.Path(sys.argv[0]).resolve().parent))\n"
             "runpy.run_path(sys.argv[0], run_name='__main__')\n")
ORDERED = (("loadout/guards/layout/guard.py", "--homes"),            # each home's README index
           ("loadout/guards/layout/guard.py", "--selftest"),         # its "home index order" case, made to bite on Linux
           ("workshop/bench/benchGHM.py", "--map-check"))           # workshop/maps/PIECES.md and pieces.canvas
# A committed page that says it is generated (made_pages) and whose generator no ORDERED row runs needs a row here
# saying why its order cannot follow the OS's path order; one in neither is a fault, so a new generator cannot slip past.
UNORDERED = {
    "workshop/bench/liveGHM.py": "LIVE.md records a paid model run, in CASES order; livecases/*.py load sorted by name",
    "workshop/lab/gentle/gentleGHM.py": "lists no folder: RESULTS.md is its runs, in the order they ran",
    "workshop/lab/labGHM.py": "a trial page follows its .txt line by line; it lists plug-ins only for --list, by name",
    "workshop/bench/factorsGHM.py": "rglob only fills a dict; FACTORS.md rows follow LEVERS.tsv, pieces sorted by name",
    "workshop/vaults/sessions/collect.py": "session cards are sorted by name (key=f.name), never by Path",
    "workshop/research/2026-11-25_stack-experiments/run.py": "a dated research record, never written again",
    "workshop/research/2026-12-04_lace-2-map-ab/mapcard.py": "a dated research record, never written again",
    "workshop/research/2026-12-18_deck-graft/graft_map.py": "lists no folder: MAP.md rows follow LEDGER.jsonl, sorted "
                                                            "by priority, load and Deck path as strings",
}
MADE = re.compile(r"(?:^|\()[Gg]enerated (?:by|from) `?(?:python3? (?:-[BS] )*)?([\w./-]+\.py)\b", re.M)


def made_pages(top: Path = GM) -> dict:
    """Every committed page that says it is generated, by the repo path of the script it names: a line that starts
    "Generated by" and a script in backticks, or a heading "(generated by" a script, in its first 6 lines (a page
    quoting another does not count). A bare script name is the page's neighbour. Not workshop/archived/, not a
    skill eval's sample project."""
    listed = subprocess.run(["git", "-C", str(top), "ls-files", "-z"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace").stdout.split("\0")
    out: dict = {}
    for name in listed:
        if not name.endswith((".md", ".txt")) or name.startswith("workshop/archived/") or "/evals/" in name:
            continue
        try:
            with open(top / name, encoding="utf-8", errors="replace") as page:
                head = "".join(page.readline() for _ in range(6))
        except OSError:
            continue
        for script in MADE.findall(head):
            path = top / script if "/" in script else (top / name).parent / script
            if path.is_file():
                out.setdefault(path.relative_to(top).as_posix(), []).append(name)
    return out


def unordered(top: Path = GM, scripts=ORDERED, waived=None) -> list:
    """A generator with a committed page that no ORDERED row runs and UNORDERED does not explain."""
    waived = UNORDERED if waived is None else waived
    run = {script for script, *_ in scripts}
    return [f"{script} writes {', '.join(sorted(pages)[:3])}{' ...' if len(pages) > 3 else ''} and is not in "
            "ORDERED (its page is never checked with paths sorted as on Windows): add its check there, or say in "
            "UNORDERED why its order cannot follow the OS's path order"
            for script, pages in sorted(made_pages(top).items()) if script not in run and script not in waived]


def win_order(scripts=ORDERED, top: Path = GM, waived=None) -> list:
    """Each generator whose page is committed (ORDERED) still finds its page true when paths sort as Windows sorts
    them, case ignored: a sorted(Path...) that reaches committed text sorts by text (key=lambda p: p.name). A page
    that says it is generated by a script in neither ORDERED nor UNORDERED is a fault (unordered)."""
    out = unordered(top, scripts, waived)
    for script, *args in scripts:
        done = subprocess.run([sys.executable, "-S", "-B", "-c", WIN_ORDER, str(top / script), *args], cwd=top,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        if done.returncode != 0:
            last = ((done.stdout + done.stderr).strip().splitlines() or ["no output"])[-1][:140]
            out.append(f"`python {script} {' '.join(args)}` fails when paths sort as on Windows (case ignored): {last}. "
                       "Sort what reaches the page by text: sorted(..., key=lambda p: p.name)")
    return out


def win_order_selftest() -> bool:
    """A generator that lists sorted(folder.iterdir()) against its committed page holds on Linux and is caught here;
    the same one sorting by name holds both ways."""
    import tempfile
    gen = ("import sys; from pathlib import Path\nhere = Path(sys.argv[0]).resolve().parent / 'box'\n"
           "listed = [p.name for p in sorted(here.iterdir(){key})]\n"
           "sys.exit(listed != (here.parent / 'PAGE.txt').read_text().split())\n")
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        (top / "box").mkdir()
        for name in ("SPARK.md", "b.md", "spark-a.json"):
            (top / "box" / name).write_text("x", encoding="utf-8")
        (top / "PAGE.txt").write_text("SPARK.md b.md spark-a.json", encoding="utf-8")
        (top / "old.py").write_text(gen.replace("{key}", ""), encoding="utf-8")
        (top / "new.py").write_text(gen.replace("{key}", ", key=lambda p: p.name"), encoding="utf-8")
        plain = subprocess.run([sys.executable, "-S", "-B", str(top / "old.py")], cwd=top).returncode
        caught = (plain == 0 or sys.platform == "win32") and len(   # on Windows the plain sort already ignores case
                  win_order((("old.py",),), top)) == 1 and win_order((("new.py",),), top) == []
        # a new generator's committed page, its script in neither list, is caught; a quote of a page is not one
        (top / "made.py").write_text("print('x')\n", encoding="utf-8")
        (top / "MADE.md").write_text("# Made\n\nGenerated by `made.py`. Never edited by hand.\n", encoding="utf-8")
        (top / "QUOTE.md").write_text("# Notes\n\n- `MADE.md:3` says: \"Generated by `old.py`\".\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(top)], capture_output=True)
        subprocess.run(["git", "-C", str(top), "add", "-A"], capture_output=True)
        new_one = unordered(top, (("new.py",),), {})
        return (caught and len(new_one) == 1 and new_one[0].startswith("made.py writes MADE.md")
                and unordered(top, (("made.py",),), {}) == [] and unordered(top, (), {"made.py": "why"}) == [])


def text() -> list:
    """A git hook has unix line ends (a CR breaks a sh hook), no code file starts with a byte-order mark, the JSON parses,
    and no path git tracks is one a Windows checkout cannot write (windows_unsafe)."""
    out = [f".githooks/{p.name} has Windows line ends" for p in sorted((GM / ".githooks").glob("*")) if p.is_file() and b"\r\n" in p.read_bytes()]
    out += [f"{rel(path)} starts with a byte-order mark" for path in CODE if path.read_bytes().startswith(b"\xef\xbb\xbf")]
    for name in (".claude/settings.json", ".mcp.json", "workshop/vaults/pieces/pieces.canvas"):
        try:
            json.loads(read(name) or "{}")
        except ValueError:
            out.append(f"{name} is not valid JSON")
    out += drive_letters(read(".mcp.json"))
    return out + windows_unsafe(p for p in git(*ASKED[4]).split("\0") if p)


def backup() -> list:
    """GithubMaster has a remote. Without one every commit exists only on this disk. Adding one is Max's to do."""
    return [] if git(*ASKED[2]).strip() else ["there is no remote, so every commit exists only on this disk"]


# ---- The words. The checks above prove the pieces work; these prove what is written about them is still true.
# What they read: every page a newcomer is sent to, and every docstring. Not the archive (history), not
# practices (Max's words, quoted as said), not insight notes (other people's words), not the handoff vault
# (what a session saw then), not a research run (it names pieces it proposes, which do not exist yet).
HERE = ("loadout", "workshop", ".githooks", "bench", "maps", "vaults", "presets", *KINDS, "stacks", "practices")
ELSEWHERE = ("docs/", "src/", "tests/", "tools/", "config/", "memory/", "dash/", "data/", "scratch/", "graphify-out/",
             ".claude/", ".obsidian/", ".git/", "~", "http")       # a path in a workspace, or outside this PC's GithubMaster
WORDS: dict = {}


def pages() -> dict:
    """Every text a reader is sent to, by its repo path: the markdown and stack files, and each code file's docstrings."""
    if not WORDS:
        roots = (G, GM / "workshop" / "bench", GM / "workshop" / "maps", GM / "workshop" / "vaults")
        skip = {"archived", "insights", "demo", "practices", "perm handoffs", "research", "evals"}
        docs = [GM / "README.md"] + sorted(p for root in roots for kind in ("*.md", "*.txt") for p in root.rglob(kind)
                                           if not skip & set(p.parts))
        WORDS.update({rel(p): p.read_text(encoding="utf-8", errors="replace") for p in docs if p.is_file()})
        for path in CODE:
            WORDS[rel(path)] = "\n".join(summary(path)["docs"])
    return WORDS


def named(text: str) -> set:
    """The words of a text that are written as a path in GithubMaster: in backticks or after C:/GithubMaster/."""
    quoted = [word for span in re.findall(r"`([^`\n]+)`", text) if not re.search(r"C:/(?!GithubMaster/)", span)
              for word in span.split()]                # a span holding another folder's path is that folder's business
    found = {word.rstrip(".,;:)") for word in quoted + re.findall(r"C:/GithubMaster/[\w.+/-]+", text)
             if "/" in word and not re.search(r"[<>*{}$|=\\]|PROJ|^C:/(?!GithubMaster/)", word)}
    return {(word.removeprefix("C:/GithubMaster/"), word.startswith("C:/GithubMaster/")) for word in found}


def ignored(word: str) -> bool:
    """A page .gitignore keeps out of git: generated here when asked (STACKS.md by the bench), so naming it is right."""
    return subprocess.run(["git", "-C", str(GM), "check-ignore", "-q", "--no-index", word], capture_output=True,
                          stdin=subprocess.DEVNULL, timeout=120).returncode == 0


def paths() -> list:
    """A page or docstring names a file or folder of GithubMaster that is not there: a rename or a move nobody followed."""
    out = []
    # the git folder every checkout shares: GM/.git in the main one; in a worktree .git is a file, the folder is the main one's
    run = subprocess.run(["git", "-C", str(GM), "rev-parse", "--git-common-dir"], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=120)
    common = Path(run.stdout.strip()) if not run.returncode else GM / ".git"
    common = common if common.is_absolute() else GM / common
    for page, text in pages().items():
        for word, rooted in sorted(named(text)):
            word = word.split("::")[0]                    # `file.py::function`, a citation graphify reads; ASKED.md checks the function
            if not rooted and (word.startswith(ELSEWHERE) or word.split("/")[0] not in HERE):   # only a path written as here
                continue
            if word.startswith(".claude/worktrees/"):     # a session's worktree is removed when its work is merged: a log names one that was
                continue
            if word.startswith(".git/"):                  # in a worktree .git is a file: .git/hooks/ is in the common git folder
                if (common / word.removeprefix(".git/")).exists():
                    continue
            if not any((base / word).exists() or rowsGHM.exists(base / word) for base in (GM, G, GM / "workshop", (GM / page).parent)) \
                    and not ignored(word):
                out.append(f"{page} names {word}, which is not there")
    return out


def retired() -> list:
    """A name git has seen renamed or deleted, that nothing in the tree or the code still carries, is written in
    backticks on a page. Backticks say "this exists, use it"; history is told in plain words."""
    gone = {part for line in git(*ASKED[3]).splitlines() if "\t" in line   # workshop/archived went to a branch whole
            and not line.split("\t")[1].startswith("workshop/archived/") for part in line.split("\t")[1].split("/")}
    live = set()
    for _, folders, names in os.walk(GM):
        folders[:] = [name for name in folders if name not in (".git", "graphify-out", "worktrees", "__pycache__")]
        live.update(folders, names)
    # only a name some page writes can be a fault: find those first. Every name git ever saw go (thousands) was searched
    # for in all the code (10 MB), 6 s of every session start's 13 (2026-12-25)
    said = [(page, span, set(re.split(r"[/\s]", span)))
            for page, text in pages().items() for span in sorted(set(re.findall(r"`([^`\n]+)`", text)))]
    gone &= set().union(*(words for _, _, words in said))
    gone = {name for name in gone - live if len(name) > 4 and re.search(r"[._-]", name)}
    if not gone:
        return []
    code = []                               # what the code itself still writes (a hook's installed name), docstrings aside
    for path in CODE:
        lines = TEXT[path].splitlines()
        for first, last in summary(path)["spans"]:
            lines[first - 1:last] = [""] * (last - first + 1)
        code += lines
    code = "\n".join(code)
    dead = {name for name in gone if name not in code}
    return [f"{page} writes `{span}`: {name} was renamed or removed"
            for page, span, words in said for name in sorted(dead & words)]


def asked_gaps(text: str | None = None) -> list:
    """Every ASKED.md ask marked `answered: no` says in a `gap:` line what is missing, so no unanswered ask is left unexplained."""
    text = (GM / "workshop" / "maps" / "ASKED.md").read_text(encoding="utf-8") if text is None else text
    out = []
    for block in re.split(r"(?m)^## ", text)[1:]:
        head = block.splitlines()[0]
        if re.search(r"(?m)^- answered: no\s*$", block) and not re.search(r"(?m)^- gap:\s*\S", block):
            out.append(f"ASKED.md: {head} is answered: no and has no gap text")
    return out


def tables() -> list:
    """Every markdown table has its header rule on its second line and the same number of cells in every row,
    so no row is left outside its table and none is cut short."""
    out = []
    for page, text in pages().items():
        if not page.endswith(".md"):
            continue
        block: list = []
        for number, line in enumerate(text.splitlines() + [""], 1):
            if line.startswith("|"):
                block.append((number, line))
                continue
            if block:
                cells = [len(re.findall(r"(?<!\\)\|", re.sub(r"`[^`]*`", "", row))) for _, row in block]
                if len(block) < 2 or not re.fullmatch(r"\|[\s:|-]+\|", block[1][1].strip()):
                    out.append(f"{page}:{block[0][0]} a table row stands outside a table")
                elif len(set(cells)) > 1:
                    out.append(f"{page}:{block[cells.index(min(cells))][0]} a table row has fewer cells than its header")
            block = []
    return out


def homes() -> list:
    """Every file in a home of workshop/maps/HOMES.txt fits that home's name rule, and each home's README block is
    the one guard.py --homes-write gives (the layout guard holds the rule; this reads it at every checkup)."""
    guard = load(G / "guards" / "layout" / "guard.py")
    return guard.homes_faults()


def generated() -> list:
    """A page that says "Generated by `X`" names a generator that is there."""
    return [f"{page} says it is generated by {tool.split()[0]}, which is not there"
            for page, text in pages().items() for tool in re.findall(r"Generated by `([^`]+)`", text)
            if tool.split()[0].endswith(".py") and not (GM / tool.split()[0]).is_file()]


STRENGTHS = ("refused", "built", "checked", "told", "promised")       # strongest first: CONSTITUTION.md, "How an article is held"


def _law_edge():
    """loadout/checks/law/law.edge/law_edge.py, loaded by path: it owns the one reading of CONSTITUTION.md, so the
    checkup after the fact and the hook at the edit cannot read the page two ways."""
    spec = importlib.util.spec_from_file_location("checkup_law_edge", GM / "loadout/checks/law/law.edge/law_edge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_LAW = _law_edge()
articles = _LAW.articles               # CONSTITUTION.md's articles: [(heading, [(strength, file, name)])]


def defines(path: Path, name: str) -> bool:
    """A Python file defines the name (a function, class or assignment at any depth); any other file holds the words."""
    if path.suffix != ".py":
        return name in path.read_text(encoding="utf-8", errors="replace")
    if path in TEXT:                   # a code file the checkup already parsed is not parsed again
        return name in summary(path)["defined"]
    return _LAW.holds(path, name)


def constitution(text: str | None = None, root: Path = GM) -> list:
    """CONSTITUTION.md is held: every article names a holder or says "promised", every holder's file is there and
    defines its name, and the page's tally of articles by their strongest holder is true. A law cannot be repealed by
    deleting what enforces it, and the page cannot claim more enforcement than it has."""
    text = read("CONSTITUTION.md") if text is None else text
    if not text:
        return ["CONSTITUTION.md is missing"]
    found, out = articles(text), []
    if not found:
        return ["CONSTITUTION.md has no articles (### <n>. <the article>)"]
    tally = dict.fromkeys(STRENGTHS, 0)
    for heading, holders in found:
        if not holders:
            out.append(f"article {heading!r} names no holder and does not say promised")
            continue
        tally[min((s for s, _, _ in holders), key=STRENGTHS.index)] += 1
        for strength, file, name in holders:
            if strength == "promised":
                continue
            if not file:
                out.append(f"article {heading!r}: a {strength} holder names no `file` `name`")
            elif not (root / file).is_file():
                out.append(f"article {heading!r}: {file} is not there (moved, renamed or deleted; re-hold the article or strike it)")
            elif not defines(root / file, name):
                out.append(f"article {heading!r}: {file} no longer " + ("defines " if file.endswith(".py") else "holds ") + name)
    inside = sum(1 for _, holders in found for s, _, _ in holders if s == "promised" and len(holders) > 1)
    said = f"Tally: {len(found)} articles. " + ", ".join(f"{tally[s]} {s}" for s in STRENGTHS) + f". {inside} promises inside held articles."
    if said not in text:
        out.append(f"CONSTITUTION.md's tally is not true; it should read: {said}")
    return out


def dispatched(source: str) -> set:
    """The verbs ghmGHM.py's main() answers: the keys of its `passing` and `doors` dicts and every string `word` is
    compared to (`word == "x"`, `word in ("x", "y")`), minus the help and version flags."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict) \
                and any(isinstance(t, ast.Name) and t.id in ("passing", "doors") for t in node.targets):
            found |= {k.value for k in node.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
        elif isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and node.left.id == "word" \
                and isinstance(node.ops[0], (ast.Eq, ast.In)):
            right = node.comparators[0]
            found |= {c.value for c in ([right] if isinstance(right, ast.Constant) else getattr(right, "elts", []))
                      if isinstance(c, ast.Constant) and isinstance(c.value, str)}
    return found - {"help", "--help", "-h", "--version", "--selftest"}


# Verbs main() dispatches that had no surface case on 2026-12-15: named debt. A NEW verb is not allowed to join it.
NO_CASE_YET = {"setup", "update"}     # 2026-12-15: the other ten got cases 36-44; these two have no offline form


def contract(text: str | None = None, door: str | None = None, cases: list | None = None, saved: set | None = None,
             main: str | None = None, cases_text: list | None = None) -> list:
    """CONTRACT.md is the whole outside of `ghm`: every command ghmGHM.py's docstring lists has a row, every verb its
    main() dispatches is in that docstring and has a row (2026-12-13: `ghm away` was wired but on neither), every surface
    case (workshop/bench/surface/cases.txt) is named in a row and has its snapshot, and every snapshot has a case.
    The box is sealed only while its label is true (2026-12-05: sessions that use GHM read this page, not the code)."""
    text = read("CONTRACT.md") if text is None else text
    if not text:
        return ["CONTRACT.md is missing: the outside of ghm has no page"]
    main_given = main is not None
    source = read("loadout/ghmGHM.py")
    door = (ast.get_docstring(ast.parse(source)) or "") if door is None else door
    if main is None:
        tree = ast.parse(source)
        main = next((ast.get_source_segment(source, f) or "" for f in tree.body
                     if isinstance(f, ast.FunctionDef) and f.name == "main"), "")
    verbs = {w for line in door.splitlines() if line.startswith("    ghm ")
             for w in re.findall(r"(?:^\s+ghm |\| )([a-z][\w-]*)", line)}
    folder = GM / "workshop" / "bench" / "surface"
    if cases is None:
        cases = [line.split("|")[0].strip() for line in read("workshop/bench/surface/cases.txt").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    saved = {p.name[:-len(".windows.txt")] if p.name.endswith(".windows.txt") else p.stem   # a case's Windows twin
             for p in folder.glob("*.txt") if p.name != "cases.txt"} if saved is None else saved
    wired = dispatched(main) if main else set()
    out = [f"ghm {v} is dispatched but not in the help" for v in sorted(wired - verbs)]
    out += [f"ghm {v} has no row in CONTRACT.md" for v in sorted(verbs | wired) if f"`ghm {v}" not in text]
    out += [f"surface case {c} is named in no CONTRACT.md row" for c in cases if c not in text]
    firsts = {line.partition("|")[2].split()[0] for line in
              (cases_text if cases_text is not None else
               read("workshop/bench/surface/cases.txt").splitlines() if main_given is False else [])
              if "|" in line and line.partition("|")[2].split() and not line.lstrip().startswith("#")}
    out += [f"ghm {v} has no surface case in cases.txt" for v in sorted(wired - firsts - NO_CASE_YET)
            if cases_text is not None or not main_given]
    out += [f"surface case {c} has no snapshot: surfaceGHM.py update {c}" for c in cases if c not in saved]
    out += [f"surface snapshot {s}.txt has no case in cases.txt" for s in sorted(saved - set(cases))]
    return out


def contract_selftest() -> bool:
    """A true page passes; a command with no row, a dispatched verb missing from the help (and from the page), a case
    with no row, a case with no snapshot and a stray snapshot are each a fault."""
    door, page = "    ghm go <x>    does\n    ghm a | b\n", "`ghm go` `ghm a` `ghm b` 01-x"
    main = ('def main(argv):\n    word = argv[0]\n    if word in ("-h", "--version", "a"):\n        return 0\n'
            '    if word == "go":\n        return 0\n    passing = {"b": "b.py"}\n    doors = {"go": go}\n')
    unseen = " ".join(contract(page, door, ["01-x"], {"01-x"}, main.replace('"b.py"}', '"b.py", "far": "f.py"}')))
    return (contract(page, door, ["01-x"], {"01-x"}, main) == []
            and "ghm b has no row" in " ".join(contract(page.replace("`ghm b`", ""), door, ["01-x"], {"01-x"}, main))
            and "ghm far is dispatched but not in the help" in unseen and "ghm far has no row" in unseen
            and "ghm far has no surface case" in " ".join(contract(page, door, ["01-x"], {"01-x"},
                                                                  main.replace('"b.py"}', '"b.py", "far": "f.py"}'),
                                                                  ["01-x | go", "02-y | b"]))
            and "02-y is named in no" in " ".join(contract(page, door, ["01-x", "02-y"], {"01-x", "02-y"}, main))
            and "has no snapshot" in " ".join(contract(page, door, ["01-x"], set(), main))
            and "03-z.txt has no case" in " ".join(contract(page, door, ["01-x"], {"01-x", "03-z"}, main)))


def constitution_selftest() -> bool:
    """A held article passes; a holder deleted, a name renamed, an unheld article and a false tally are each a fault."""
    good = ("### 0. Held.\n- checked `workshop/bench/checkupGHM.py` `constitution`: x\n- promised: y\n"
            "Tally: 1 articles. 0 refused, 0 built, 1 checked, 0 told, 0 promised. 1 promises inside held articles.\n")
    return (constitution(good) == []
            and "is not there" in " ".join(constitution(good.replace("checkupGHM.py", "gone.py")))
            and "no longer defines" in " ".join(constitution(good.replace("`constitution`", "`renamed`")))
            and "names no holder" in " ".join(constitution(good + "### 1. Unheld.\n"))
            and "tally is not true" in " ".join(constitution(good.replace("1 checked", "1 refused"))))


def idle_pieces() -> list:
    """WARNINGS, not faults: retireGHM's idle list, pieces no preset, stack or code names and nothing measured. On
    2026-12-18 198 of 543 had piled up unseen; each one tried and sorted (workshop/research/2026-12-18_idle-triage.md).
    Named at every checkup so a new idle piece is wired into a stack or retired while its maker still remembers it."""
    usage = GM / "workshop/bench/usage.txt"
    return load(GM / "workshop/bench/retireGHM.py").retire_idle(
        GM, rowsGHM.text(usage, "ignore"))


def bench_meters() -> list:
    """Start stampGHM check beside the checks (its own process, 0.2 s, so the checkup waits no longer). Until 2026-12-29
    it ran only when asked, and 13 of 13 verdict pages sat unstamped unseen. metabolismGHM check was tried here too and
    left out: at 6.7 s it was the checkup's long pole (6.0 s -> 7.5 s); nightshift's task reads it instead."""
    tools = (("stampGHM.py", "check"),)
    return [subprocess.Popen([sys.executable, "-B", str(GM / "workshop/bench" / name), arg], cwd=GM, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8",
                             errors="replace") for name, arg in tools]


def bench_warns(jobs: list) -> list:
    """WARNINGS, not faults, from the jobs bench_meters started: research verdict pages with no pieces_sha stamp (their
    verdict may be about pieces that changed since)."""
    out = []
    try:
        stamp, = (job.communicate(timeout=120)[0] for job in jobs)
    except subprocess.TimeoutExpired:
        for job in jobs:
            job.kill()
        return ["the stamp check passed 120 s: run it alone"]
    m = re.search(r"(\d+) print a verdict table; (\d+) of those are stamped", stamp)
    if m and int(m.group(1)) > int(m.group(2)):
        out.append(f"{int(m.group(1)) - int(m.group(2))} of {m.group(1)} research verdict pages carry no pieces_sha stamp "
                   "(`python -B workshop/bench/stampGHM.py check`): a verdict may be about pieces that changed since")
    return out


def moment() -> list:
    """No piece is born without a moment, and none loses the one it had (wakesGHM.check: read from the code that wakes it,
    not from what is written about it). Its proof, the moment played in a fresh install, is moments.base's selftest."""
    return load(GM / "workshop/bench/wakesGHM.py").check(GM)


PRESETS_USE = "loadout/presets/use"
BRAIN_FIND = 'python -B "$(ghm where)/loadout/brainpath.py" find WORDS'    # works in any workspace; `no library` without brain
SLASH_LIBRARIAN = re.compile(r"(?<![\w/.-])/librarian\b")         # the slash command, not a path that ends in it
BRAIN_PATH = re.compile(r"\.\./brain\b|[Cc]:[\\/]+brain\b")


def preset_brain(root: Path | None = None) -> list:
    """No preset under loadout/presets/use names ../brain or C:/brain. A preset is applied to any workspace, and one
    without Max's brain repo beside it got a dead command and no skills (2026-12-31): say
    `python -B "$(ghm where)/loadout/brainpath.py" find WORDS`, which finds brain or says `no library`. Nor may a
    preset send sessions to `/librarian` unless one of its pieces installs that skill: the librarian skill lives only
    in GithubMaster's own .claude/skills, so elsewhere the slash command does not exist (2027-01-01)."""
    root = GM if root is None else root
    out = []
    for path in sorted((root / PRESETS_USE).glob("*.json")):
        text = path.read_text(encoding="utf-8", errors="replace")
        hit = BRAIN_PATH.search(text)
        if hit:
            out.append(f"{path.relative_to(root).as_posix()} names {hit.group(0)}: a preset may not depend on the brain repo "
                       f"being beside it; write `{BRAIN_FIND}`")
        try:
            preset = json.loads(text)
        except ValueError:
            continue
        says = any(SLASH_LIBRARIAN.search(line) for line in preset.get("workflow", []) if isinstance(line, str))
        installs = any("librarian" in str(piece) for piece in preset.get("pieces", []))
        out += [f"{path.relative_to(root).as_posix()} tells sessions to run /librarian but installs no librarian skill; "
                f"write `{BRAIN_FIND}`"] * (says and not installs)
    return out


# GithubMaster's librarian runs brain's finder instead of carrying a copy of brain's skill, so the drift check passes it
# over, by name. Which repo owns it is Max's call (plan.max, 2027-01-01): its From column stays `brain`, untouched here.
POINTERS = {"librarian"}

# Lines GithubMaster added to a `From: brain` skill on purpose, each recorded under "Changed from the source copies" in
# .claude/skills/README.md: brain_drift leaves them out, so it never asks a session to undo them (skill -> lines).
KEPT_LOCAL = {"staged-secret-scan": (
    "import os   # the fixture repo answers to no machine's git config (the bench plays a hostile one: autocrlf, hooks)",
    'os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")')}


def brain_rows(readme: str) -> list:
    """The skills .claude/skills/README.md says came from brain (its From column is `brain`, or starts `brain (`),
    less POINTERS."""
    out = []
    for line in readme.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 3 and (cells[-1] == "brain" or cells[-1].startswith("brain (")):
            out += [name.strip() for name in cells[0].split(",") if name.strip() and name.strip() not in POINTERS]
    return out


def _brain_kept(raw: bytes, local: tuple = ()) -> list:
    """The lines brain_drift compares, brain's part only: not a line that runs a command (`python ...`: GithubMaster's
    own paths), not the frontmatter `description:` line, nothing from `## Original description` on (GithubMaster's
    approved rewrite of every description, commit e05d45791, recorded in .claude/skills/README.md), and none of
    `local`, the skill's KEPT_LOCAL lines. Line endings are made LF first: a Windows checkout's CRLF file against
    brain's LF blob is no drift."""
    text = raw.decode("utf-8", "replace").replace("\r\n", "\n")
    lines = text.split("\n## Original description", 1)[0].splitlines()
    return [line for line in lines if "`python" not in line and not line.startswith("description:") and line.strip() not in local]


def brain_drift(root: Path | None = None, lib: Path | None = None) -> list:
    """WARNINGS, not faults: a skill .claude/skills/README.md marks `From: brain` whose files differ from brain's
    committed copy (<library>/<name>/), when brain's library is here. What GithubMaster changed on purpose is not
    compared (_brain_kept). It states the difference only: which copy owns a shared skill, and whether or which way to
    sync it, is Max's to decide; brain's bytes never fail GithubMaster
    (2026-12-31: 9 of 29 shared skills had drifted with nothing to say so). The library is brainpath.library(), so
    SKILL_LIBRARY is used as it is, whatever its folder is called; its repo is what git says holds it."""
    root = GM if root is None else root
    if lib is None:
        import brainpath
        lib = brainpath.library(root)
    if lib is None or not Path(lib).is_dir():
        return []
    where = subprocess.run(["git", "-C", str(lib), "rev-parse", "--show-toplevel", "--show-prefix"], capture_output=True)
    if where.returncode != 0 or len(where.stdout.decode().splitlines()) < 2:
        return []
    top, prefix = where.stdout.decode().splitlines()[:2]
    ask = lambda *a: subprocess.run(["git", "-C", top, *a], capture_output=True)           # noqa: E731
    ref = next((r for r in ("refs/remotes/origin/HEAD", "refs/remotes/origin/main", "HEAD")
                if ask("rev-parse", "-q", "--verify", r + "^{commit}").returncode == 0), None)
    if ref is None:
        return []
    out = []
    readme = root / ".claude/skills/README.md"
    for name in brain_rows(readme.read_text(encoding="utf-8") if readme.is_file() else ""):
        here = root / ".claude/skills" / name
        listed = ask("ls-tree", "-r", "--name-only", ref, f"{prefix}{name}/").stdout.decode().split()
        if not here.is_dir() or not listed:
            continue
        local = KEPT_LOCAL.get(name, ())
        differ = [rel_name for rel_name in (one.split(f"{prefix}{name}/", 1)[1] for one in listed)
                  if (here / rel_name).is_file()
                  and _brain_kept(ask("show", f"{ref}:{prefix}{name}/{rel_name}").stdout, local)
                  != _brain_kept((here / rel_name).read_bytes(), local)]
        if differ:
            out.append(f".claude/skills/{name} (From: brain) differs from brain's {prefix}{name} at {ref.rsplit('/', 1)[-1]}: "
                       f"{', '.join(differ)}; which copy owns it, and whether to sync, is Max's to decide")
    return out


def brain_checks_selftest() -> bool:
    """A preset naming ../brain or C:/brain is a fault, the brainpath command is none; a preset saying `/librarian`
    is a fault unless a piece of it installs the librarian. A `From: brain` row whose file differs from brain's commit
    is a warning; the same file, or one differing only on a `python` line, in its description or by a KEPT_LOCAL line,
    is none, and so is a POINTERS row. SKILL_LIBRARY may be named anything."""
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    use = tmp / "ghm" / PRESETS_USE
    use.mkdir(parents=True)
    (use / "good.json").write_text(json.dumps({"workflow": [f"6. Skills: `{BRAIN_FIND}`"]}), encoding="utf-8")
    (use / "ships.json").write_text('{"pieces": ["librarian.base"], "workflow": ["6. Skills: `/librarian WORDS`"]}', encoding="utf-8")
    clean = preset_brain(tmp / "ghm")
    (use / "bad.json").write_text('{"workflow": ["6. `python3 ../brain/skill-library/librarian/find.py x` (PC: C:/brain)"]}',
                                  encoding="utf-8")
    (use / "dead.json").write_text('{"pieces": ["tools.lean"], "workflow": ["6. Skills: `/librarian WORDS`"]}', encoding="utf-8")
    faulted = preset_brain(tmp / "ghm")
    brain = tmp / "brain"
    shelf = brain / "shelf"                              # SKILL_LIBRARY, not named skill-library
    (shelf / "kept").mkdir(parents=True)
    (shelf / "librarian").mkdir(parents=True)
    page = "---\nname: kept\ndescription: {d}\n---\none\n`python kept.py --repo C:/x`\ntwo\n{tail}"
    (shelf / "kept" / "SKILL.md").write_text(page.format(d="Brain's words.", tail=""), encoding="utf-8")
    (shelf / "librarian" / "SKILL.md").write_text("brain's librarian\n", encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
        subprocess.run(["git", "-C", str(brain), *cmd], capture_output=True, env=env)
    skills = tmp / "ghm" / ".claude" / "skills"
    (skills / "kept").mkdir(parents=True)
    (skills / "librarian").mkdir(parents=True)
    (skills / "README.md").write_text("| Skill | Use | From |\n|---|---|---|\n| kept | x | brain |\n| own | y | GithubMaster |\n"
                                      "| librarian | z | brain |\n", encoding="utf-8")
    (skills / "librarian" / "SKILL.md").write_text("GithubMaster's pointer\n", encoding="utf-8")
    (skills / "kept" / "SKILL.md").write_text(page.format(d="Use when x.", tail="\n## Original description\n\nBrain's words.\n")
                                              .replace("kept.py --repo C:/x", ".claude/skills/kept/kept.py --repo ."), encoding="utf-8")
    level = brain_drift(tmp / "ghm", shelf)
    crlf_page = skills / "kept" / "SKILL.md"
    crlf_page.write_bytes(crlf_page.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))    # a Windows autocrlf checkout
    level += brain_drift(tmp / "ghm", shelf)
    kept = list(KEPT_LOCAL.items())[0]
    (shelf / kept[0]).mkdir(parents=True)
    (shelf / kept[0] / "x.py").write_text("a\nb\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(brain), "add", "-A"], capture_output=True, env=env)
    subprocess.run(["git", "-C", str(brain), "commit", "-qm", "y"], capture_output=True, env=env)
    (skills / kept[0]).mkdir(parents=True)
    (skills / kept[0] / "x.py").write_text("a\n    " + "\n    ".join(kept[1]) + "\nb\n", encoding="utf-8")
    (skills / "README.md").write_text((skills / "README.md").read_text() + f"| {kept[0]} | w | brain |\n", encoding="utf-8")
    local = brain_drift(tmp / "ghm", shelf)
    (skills / kept[0] / "x.py").write_text("a\nb, changed here\n", encoding="utf-8")
    local_drift = brain_drift(tmp / "ghm", shelf)
    (skills / kept[0] / "x.py").write_text("a\nb\n", encoding="utf-8")
    (skills / "kept" / "SKILL.md").write_text("one\ntwo, changed here\n", encoding="utf-8")
    drift = brain_drift(tmp / "ghm", shelf)
    return (clean == [] and sorted(f.split(" ")[0].rsplit("/", 1)[-1] for f in faulted) == ["bad.json", "dead.json"]
            and brain_rows((skills / "README.md").read_text()) == ["kept", kept[0]]
            and level == [] and local == [] and len(local_drift) == 1 and kept[0] in local_drift[0]
            and len(drift) == 1 and "kept" in drift[0] and "sync" not in drift[0].split(";")[0] and "by hand" not in drift[0]
            and "Max's to decide" in drift[0]
            and brain_drift(tmp / "ghm", tmp / "none") == [])


def unheeded() -> list:
    """WARNINGS, not faults: pieces that woke often on this computer and never changed what Claude did next (ears.py's
    tally, three at most). Empty where nothing is tallied: CI, a fresh clone."""
    return load(GM / "workshop/bench/wakesGHM.py").dull()[:3]


def small_verdicts(root: Path | None = None) -> list:
    """WARNINGS, not faults: a skill eval's RESULTS.md that reports TIE, WIN or LOSS on fewer than MIN_CASES (6)
    cases. Under 6 no sign test can be under ALPHA, so such a verdict is TOO FEW, not a TIE or a WIN (benchGHM.
    case_verdict; card 2026-11-28_ExCM5BsC). Cases are read from an `N won / M lost / K tied` count near the verdict
    line, else `N cases` on it, else the rows of the page's first `| case |` table."""
    out = []
    for page in sorted((root or G / "skills").rglob("evals/RESULTS.md")):
        lines = page.read_text(encoding="utf-8", errors="replace").splitlines()
        table = 0
        for n, line in enumerate(lines):
            if re.match(r"\|\s*case\s*\|", line, re.I):
                table = next((k for k, row in enumerate(lines[n + 2:]) if not row.startswith("|")), len(lines) - n - 2)
                break
        said = [n for n, line in enumerate(lines) if re.match(r"\s*(verdict|`?VERDICT:)", line, re.I)
                and re.search(r"\b(TIE|WIN|LOSS|TOO FEW)\b", line)]
        if not said or "TOO FEW" in lines[said[-1]]:      # the newest verdict (pages grow at the end) is the one that counts
            continue
        n = said[-1]
        counts = re.search(r"(\d+) won\s*/\s*(\d+) lost\s*/\s*(\d+) tied", " ".join(lines[n:n + 2]))
        stated = re.search(r"\((\d+) cases?\b", lines[n]) or re.search(r"\b(\d+) cases?\b", lines[n])
        cases = sum(map(int, counts.groups())) if counts else int(stated.group(1)) if stated else table
        if cases < 6:
            out.append(f"{page.relative_to(root or G / 'skills').parent.parent.as_posix()} ({cases} cases, needs {6 - cases} more cases)")
    return sorted(out)


def small_verdicts_selftest() -> bool:
    import tempfile
    root = Path(tempfile.mkdtemp())
    pages = {"a/a.x": "| case | with |\n|---|---|\n| one | 1 |\n| two | 0 |\n\nVerdict for every case: TIE by construction.\n",
             "b/b.x": "Verdict (verdict.py): `VERDICT: TIE (p=0.5)`, 2 won / 0 lost / 1 tied.\n",
             "c/c.x": "Verdict: WIN, 6 won / 0 lost / 1 tied.\n",
             "d/d.x": "Verdict: TOO FEW (2 cases; 6 needed).\n",
             "e/e.x": "VERDICT: with_skill vs without_skill: TIE (p=0.250)\n",
             "f/f.x": "Verdict: TIE (2 cases).\n\n## Re-run\n\nVerdict (2026-12-13): TOO FEW (2 cases; 6 needed).\n"}
    for rel, text in pages.items():
        (root / rel / "evals").mkdir(parents=True)
        (root / rel / "evals" / "RESULTS.md").write_text(text, encoding="utf-8")
    return small_verdicts(root) == ["a/a.x (2 cases, needs 4 more cases)", "b/b.x (3 cases, needs 3 more cases)",
                                     "e/e.x (0 cases, needs 6 more cases)"]


DESC_GLOBS = ("loadout/skills/**/SKILL.md", ".claude/skills/**/SKILL.md", "apps/*plugin*/skills/**/SKILL.md",
              ".claude/agents/*.md", "loadout/**/agents/*.md")
# 250 = skillListingMaxDescChars in every preset (listing cut); 2026-12-23 data: median 292, p90 385 B, so 250 flags 72%: warn one by one only past 500 (above p90+), count the rest.
DESC_CAP, DESC_BIG = 250, 500
DESC_EXAMPLE = re.compile(r"\buse (when|for|it|this|to|before|after|proactively|whenever)\b|\buse (only |right |just )?(when|after|before)\b|\buse at the (start|beginning|end)\b|\bwhen (the user|you|asked|asking|user|a user)\b|"
                          r"\btrigger|\be\.g\.|\bfor example\b|`[^`]+`|[\"\u201c][^\"\u201d]{3,}[\"\u201d]|(?<!\w)'[^'\s][^']*\s[^']*[^'\s]'(?!\w)|(?<!\w)/[a-z][\w-]+|\.py\b|\b(invoke|run|ask)s? ", re.I)


def description_of(text: str) -> str | None:
    """The frontmatter `description:` of a SKILL.md or agent .md (plain, quoted, or a `>`/`|` block), None if there is none."""
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return None
    lines = m.group(1).splitlines()
    for i, line in enumerate(lines):
        if line.startswith("description:"):
            first = line[len("description:"):].strip()
            rest = []
            for more in lines[i + 1:]:
                if more[:1] in (" ", "\t") or not more.strip():
                    rest.append(more.strip())
                else:
                    break
            if first[:1] in ">|":
                value = " ".join(x for x in rest if x)
            else:
                value = " ".join([first] + [x for x in rest if x])
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1].replace('\\"', '"')
            return value.strip()
    return None


def descriptions(root: Path | None = None) -> list:
    """(path, bytes, has_example) for every description the model is shown: each SKILL.md and agent .md. Bytes are UTF-8;
    an empty or missing description has 0 bytes and no example. Sorted largest first."""
    base = root or GM
    files = {f for pattern in DESC_GLOBS for f in base.glob(pattern) if not {"archived", "evals"} & set(f.parts)}
    out = []
    for f in files:
        d = description_of(f.read_text(encoding="utf-8", errors="replace")) or ""
        out.append((f.relative_to(base).as_posix(), len(d.encode("utf-8")), bool(DESC_EXAMPLE.search(d))))
    return sorted(out, key=lambda r: (-r[1], r[0]))


def description_warns(root: Path | None = None) -> list:
    """WARNINGS, not faults: descriptions past DESC_CAP bytes (cut in the listing), empty ones, and ones with no example call
    or trigger (the model then has nothing to match a request against)."""
    rows = descriptions(root)
    out = []
    for path, size, example in rows:
        if size == 0:
            out.append(f"{path}: description is empty or missing")
        elif size > DESC_BIG:
            out.append(f"{path}: description is {size} bytes (listing keeps {DESC_CAP}; warn past {DESC_BIG})")
    cut = sum(size > DESC_CAP for _, size, _ in rows)
    if cut:
        out.append(f"{cut} of {len(rows)} descriptions are over {DESC_CAP} bytes, so the listing cuts them")
    noex = [path for path, size, example in rows if size and not example]
    if noex:
        out.append(f"{len(noex)} of {len(rows)} descriptions carry no example call or trigger (use when ..., a quoted phrase, a command): "
                   + ", ".join(p.split("/skills/")[-1].replace("/SKILL.md", "") if "/skills/" in p else p for p in noex[:8]) + (" ..." if len(noex) > 8 else ""))
    return out


def descriptions_selftest() -> bool:
    import tempfile
    root = Path(tempfile.mkdtemp())
    pages = {"loadout/skills/a/SKILL.md": "---\nname: a\ndescription: Use when the user asks for x.\n---\n",
             "loadout/skills/b/SKILL.md": "---\nname: b\ndescription: Does a thing.\n---\n",
             ".claude/skills/c/SKILL.md": "---\nname: c\ndescription: >\n  Folded text\n  runs `c.py` here.\n---\n",
             ".claude/agents/d.md": "---\nname: d\n---\n",
             "loadout/guards/g/agents/e.md": '---\nname: e\ndescription: "' + "x" * 600 + '"\n---\n',
             "loadout/skills/f/SKILL.md": "---\nname: f\ndescription: Does f. Use right after a merge.\n---\n",
             "loadout/skills/h/SKILL.md": "---\nname: h\ndescription: Does h. Use at the start of work.\n---\n",
             "loadout/skills/i/SKILL.md": "---\nname: i\ndescription: Does i when someone says 'review this diff'.\n---\n",
             "loadout/skills/j/SKILL.md": "---\nname: j\ndescription: Doesn't fix what isn't broken.\n---\n",
             "loadout/skills/k/SKILL.md": "---\nname: k\ndescription: Keeps notes; use at least two sources.\n---\n",
             "loadout/skills/l/SKILL.md": "---\nname: l\ndescription: Tables of data, use once per file.\n---\n",
             "loadout/skills/m/SKILL.md": "---\nname: m\ndescription: Lists the 'serde_json' crate docs.\n---\n"}
    for rel, text in pages.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    got = {p: (n, e) for p, n, e in descriptions(root)}
    warns = " ".join(description_warns(root))
    return (got["loadout/skills/a/SKILL.md"] == (29, True) and got["loadout/skills/b/SKILL.md"][1] is False
            and got[".claude/skills/c/SKILL.md"][1] is True and got[".claude/agents/d.md"] == (0, False)
            and got["loadout/guards/g/agents/e.md"][0] == 600 and "d.md: description is empty" in warns
            and "e.md: description is 600 bytes" in warns and "6 of 12" in warns
            and got["loadout/skills/f/SKILL.md"][1] and got["loadout/skills/h/SKILL.md"][1] and got["loadout/skills/i/SKILL.md"][1]
            and got["loadout/skills/j/SKILL.md"][1] is False and got["loadout/skills/k/SKILL.md"][1] is False
            and got["loadout/skills/l/SKILL.md"][1] is False and got["loadout/skills/m/SKILL.md"][1] is False)


CHECKS = [compiles, loads, docstring, shape, twice, stdlib, in_place, worktree, wired, one_name, protects, no_cache, leaks, one_limit,
          stacks, order, copies, installed, native_prompt, map_, proof, default, needs, incidents, kinds, readme, figures, guards, checklist, root, text, backup,
          paths, retired, tables, generated, homes, constitution, windows, win_order, contract, hooks, preflight, argv_repo, asked_gaps,
          hooklogs, moment, preset_brain]


# The checks split across processes, so the slowest one, not the sum, is the wait. loads (it runs every installer)
# needs no parse and starts first; the files are then parsed side by side, one share a CPU, while the checks that
# read no summary run; the rest share the summaries (2026-12-13: one process parsing all 621 files was half the wait).
EARLY = ("loads",)
GROUPS = (("paths",), ("retired",))
PARSED = ("compiles", "docstring", "twice", "stdlib", "no_cache", "installed", "guards", "root", "text", "backup", "tables",
          "generated", "constitution")     # read summaries, so run once they are in; one missing here is slower, not wrong


def run(check) -> list[str]:
    try:
        return [f"{check.__name__.strip('_').replace('_', ' '):11} {line}" for line in check()]
    except Exception as error:          # a check that cannot run is itself a fault, never a silent pass
        return [f"{check.__name__.strip('_'):11} COULD NOT RUN: {type(error).__name__}: {error}"]


def fork(group: list, work=None) -> tuple:
    """Run a group of checks in a child process; its lines come back through a pipe. git's answers (RUNNING) are
    each read by the one check that asked, in whichever process that check runs. With work, the child sends back
    what work() returns instead."""
    read_end, write_end = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_end)
        try:
            data = json.dumps(work() if work else {check.__name__: run(check) for check in group}).encode()
            with os.fdopen(write_end, "wb") as pipe:
                pipe.write(data)
        finally:
            os._exit(0)
    os.close(write_end)
    return pid, read_end, group


def collect(child: tuple) -> dict:
    pid, read_end, group = child
    with os.fdopen(read_end, "rb") as pipe:
        data = pipe.read()
    os.waitpid(pid, 0)
    try:
        return json.loads(data)
    except ValueError:                  # a child that died is a fault of each of its checks, never a silent pass
        return {c.__name__: [f"{c.__name__.strip('_'):11} COULD NOT RUN: its process died"] for c in group}


def build_map(always: bool = False) -> None:
    """Write PIECES.md and pieces.canvas from the pieces on disk (under a second) when they are missing or list other
    pieces than the disk holds: they are generated and not committed, so a fresh clone has none until this or
    `benchGHM.py --map` runs. Run before any check reads them (the doctor calls faults() at session start)."""
    if not always and not map_():
        return
    subprocess.run([sys.executable, "-B", str(GM / "workshop/bench/benchGHM.py"), "--map"], cwd=GM, capture_output=True,
                   timeout=300)


SLOW = ("win_order",)       # runs three generators over again: 5 of the 10 s a bare `ghm` took here (2026-12-26). A question about
# this PC does not need it, and the gate, verifyGHM and CI run this file itself, where nothing is left out.


def faults(parallel: bool = True, without: tuple = ()) -> list[str]:
    """Every check's faults, in CHECKS order, less the checks named in `without` (the doctor leaves out SLOW). With fork (Linux, macOS) groups of checks run side by side; the
    answer is the same as one process running them in turn (`--serial` runs them so, to compare)."""
    build_map()
    ask()
    checks = [check for check in CHECKS if check.__name__ not in without]
    if not parallel or not hasattr(os, "fork") or sys.platform == "win32":
        return [line for check in checks for line in run(check)]
    named = {check.__name__: check for check in checks}
    pick = lambda names: [named[name] for name in names if name in named]          # noqa: E731
    children = [fork(pick(EARLY))]
    shares = [[0] for _ in range(workers())]     # [bytes, files...]: largest file first, to the share with fewest bytes
    for path in sorted(TEXT, key=lambda p: len(TEXT[p]), reverse=True):
        share = min(shares, key=lambda share: share[0])
        share[0] += len(TEXT[path])
        share.append(path)
    shares = [share[1:] for share in shares]
    parsers = [fork([], lambda share=share: summaries(share)) for share in shares] if len(shares) > 1 else []
    taken = set(EARLY).union(*GROUPS)
    found = {check.__name__: run(check) for check in checks if check.__name__ not in taken | set(PARSED)}
    if not parsers:
        summaries(shares[0])
    else:                               # parsed side by side, before the next forks: every process shares the summaries
        for parser in parsers:
            with os.fdopen(parser[1], "rb") as pipe:
                data = pipe.read()
            os.waitpid(parser[0], 0)
            try:
                SUMMARY.update({Path(path): said for path, said in json.loads(data).items()})
            except ValueError:
                pass                    # a parser that died: each check parses what it reads itself
    children += [fork(pick(group)) for group in GROUPS]
    found.update({check.__name__: run(check) for check in checks if check.__name__ not in taken | set(found)})
    for child in children:
        found.update(collect(child))
    return [line for check in checks for line in found[check.__name__]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build_map(always=True)
    meters = bench_meters()
    found = faults(parallel="--serial" not in sys.argv)
    small = small_verdicts()
    idle = idle_pieces()
    desc = description_warns()
    print("".join(line + "\n" for line in found) + "".join(f"WARN {line}: reports TIE, WIN or LOSS on under 6 cases "
          f"(that is TOO FEW, no verdict; benchGHM.MIN_CASES)\n" for line in small)
          + (f"WARN {len(idle)} idle pieces (no preset, stack or code uses them, nothing measured them; "
             f"`python -B workshop/bench/retireGHM.py idle`, then wire each into a stack or retire it): "
             + ", ".join(p.rsplit("/", 1)[-1] for p in idle) + "\n" if idle else "")
          + "".join(f"WARN {line}\n" for line in [*unheeded(), *desc, *brain_drift()])
          + "".join(f"WARN {line}\n" for line in bench_warns(meters))
          + f"{len(CHECKS)} checks, {len(found)} faults")
    sys.stdout.flush()
    os._exit(1 if found else 0)        # not sys.exit: freeing every parse tree at exit cost 1 to 3 s (doctorGHM.leave)
