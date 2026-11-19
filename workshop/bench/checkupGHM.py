"""checkupGHM, GithubMaster's own checkup: 25 ways the doctor examines its parts and its whole. It changes nothing.

    python loadout/doctorGHM.py <GithubMaster>      runs these after the workspace checks
    python workshop/bench/checkupGHM.py                    only these; exit 1 if any fault

The bench proves pieces stack by installing them (minutes). This reads the repo as it stands (under a
second), so it can run at every session start. Each check is one function that returns its fault lines.
  Parts   compiles, loads, docstring, shape, stdlib, in place, worktree, wired, one name, protects, no cache, one limit
  Whole   stacks, order, copies, map, proof, incidents, kinds, readme, guards, checklist, root, text, backup
What each one means is the docstring of its function.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True     # it loads the bench to compare stacks, and must leave no cache among the code
GM = Path(__file__).resolve().parents[2]
G = GM / "loadout"
sys.path.insert(0, str(G))
import applyGHM  # noqa: E402
KINDS = ("starts", "guards", "checks", "kits")
CODE = [p for root in (G, GM / "workshop" / "bench", GM / "workshop" / "vaults") for p in sorted(root.rglob("*.py"))
        if "skeleton" not in p.parts]
PIECES = sorted(p for kind in KINDS for p in (G / kind).glob("*/*") if p.is_dir())
HOOKS = sorted([p for piece in PIECES if (piece / "install.py").is_file() for p in piece.glob("*.py") if p.name != "install.py"]
               + [G / "guards" / "layout" / "guard.py"])       # the files installers copy into a workspace
SHORT = {piece.name for piece in PIECES}
TEXT = {p: p.read_text(encoding="utf-8", errors="replace") for p in CODE}
STACKS = {p.stem: [line.split()[0] for line in p.read_text(encoding="utf-8").splitlines()
                   if line.strip() and not line.startswith(("#", "stack "))] for p in sorted((G / "stacks").glob("*.txt"))}
rel = lambda path: path.relative_to(GM).as_posix()        # noqa: E731
TREES: dict = {}                   # each code file is parsed once, however many checks read it
ASKED = (("rev-parse", "--git-path", "hooks"), ("status", "--porcelain"), ("remote",))
RUNNING: dict = {}                 # git asked at the start, so its wait overlaps the reading (a git start costs up to 1 s here)


def tree(path: Path) -> ast.Module:
    if path not in TREES:
        TREES[path] = ast.parse(TEXT[path])
    return TREES[path]


def start(args: tuple) -> subprocess.Popen:
    return subprocess.Popen(["git", "-C", str(GM), *args], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")


def ask() -> None:
    """Start the git questions the checks ask, so git answers while the files are read. The doctor calls it first."""
    for args in ASKED:
        if args not in RUNNING:
            RUNNING[args] = start(args)


def git(*args: str) -> str:
    """git's answer in GithubMaster, from the process faults() started early when it did."""
    run = RUNNING.pop(args, None) or start(args)
    return run.communicate()[0]


def read(name: str) -> str:
    path = GM / name
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def compiles() -> list:
    """Every code file parses."""
    out = []
    for path in TEXT:
        try:
            tree(path)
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
    return [f"{rel(path)} has no docstring" for path in TEXT if not ast.get_docstring(tree(path))]


def shape() -> list:
    """A piece is <kind>/<thing>/<thing>.<variant>/."""
    return [f"{rel(piece)} is not named {piece.parent.name}.<variant>" for piece in PIECES
            if not piece.name.startswith(piece.parent.name + ".")]


def stdlib() -> list:
    """A hook runs as `python -S`, without installed packages: it may import only the standard library and its neighbours."""
    ours = {p.stem for p in CODE} | {"session_guard"}       # guard.py under the name it is installed as
    return [f"{rel(path)} imports {name}" for path in HOOKS for node in ast.walk(tree(path))
            for name in ([a.name for a in node.names] if isinstance(node, ast.Import) else
                         [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            if name.split(".")[0] not in sys.stdlib_module_names and name.split(".")[0] not in ours]


def in_place() -> list:
    """A hook finds the repo root whether it was copied into .claude/hooks/ or runs where it lives, as GithubMaster runs it."""
    return [f"{rel(path)} takes the root from parents[2], so it only works once copied" for path in HOOKS
            if re.search(r"Path\(__file__\)\.resolve\(\)\.parents\[2\]", TEXT[path])]


PROJECT = {     # hook files that serve the repository and not one checkout of it, and why: these do not turn to a worktree
    "rtk_guard.py": "reads the permission rules in force, which are the main checkout's",
    "subagent_start.py": "runs the main checkout's SessionStart hooks and hands each the event, so each turns for itself",
    "skills_start.py": "prints the repo's list of skills, which is the owner's and the same in every checkout",
    "graph_repos.py": "keeps one graph across repos, named for the main checkout",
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
        for node in ast.walk(tree(path)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("python ") \
                    and "$CLAUDE_PROJECT_DIR" in node.value and not re.match(r"python (-S )?-B ", node.value):
                out.append(f"{rel(path)}: `{node.value[:50]}` has no -B")
    return out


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


def map_() -> list:
    """workshop/maps/PIECES.md lists exactly the pieces on disk: a new piece, and the bench was not run since."""
    listed = set(re.findall(r"^\| `([^`]+)` \|", read("workshop/maps/PIECES.md"), re.M))
    have = {p.relative_to(G).as_posix() for p in PIECES if (p / "install.py").is_file() or p.parts[-3] == "starts"}
    return [f"{piece} is on disk and not in PIECES.md: run the bench" for piece in sorted(have - listed)] + \
           [f"{piece} is in PIECES.md and not on disk: run the bench" for piece in sorted(listed - have)]


def proof() -> list:
    """workshop/bench/STACKS.md proves every stack file, and nothing in its stacks or selftests failed."""
    page = read("workshop/bench/STACKS.md")
    proven = page.split("## Every pair")[0]
    out = [f"stack {name} has no row in STACKS.md: run the bench" for name in STACKS
           if name != "project" and f"**stack {name}**" not in proven]
    return out + [f"STACKS.md records a failure: {line[:90]}" for line in proven.splitlines() if "✗" in line]


def incidents() -> list:
    """Every real mistake in incidents.txt was replayed, and none is open."""
    cases = [line for line in read("workshop/bench/incidents.txt").splitlines() if line.strip() and line[0] != "#"]
    rows = [line for line in read("workshop/bench/INCIDENTS.md").splitlines() if line.startswith(("| ✓", "| ✗"))]
    return ([f"{len(cases)} incidents are written down and {len(rows)} were replayed: run the bench with --incidents"]
            if len(cases) != len(rows) else []) + [f"an incident is open: {row[:90]}" for row in rows if "OPEN" in row]


def kinds() -> list:
    """README's table of kinds names exactly the folders of loadout/."""
    named = set(re.findall(r"^\| `(\w+)/` \|", read("README.md"), re.M))
    have = {p.name for p in G.iterdir() if p.is_dir()}
    return [f"loadout/{name}/ is not in README's kinds" for name in sorted(have - named)] + \
           [f"README names the kind {name}/, which is not a folder" for name in sorted(named & set(KINDS + ("stacks", "practices")) - have)]


def readme() -> list:
    """Every file or folder README names in backticks is there."""
    out = []
    for name in sorted(set(re.findall(r"`([\w.+/-]+)`", read("README.md")))):
        top = name.split("/")[0]
        # a config/ path is left out: README names lists that live in a workspace, not here
        path = GM / name if top in ("loadout", "workshop", ".githooks", ".claude") else G / name if top in KINDS + ("stacks",) else None
        if path and "/" in name and not path.exists():
            out.append(f"README names {name}, which is not there")
    return out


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


def root() -> list:
    """Nothing lies at the root that git neither tracks nor ignores, and no cache folder sits among the code."""
    status = git(*ASKED[1])
    out = [f"{line[3:]} is at the root, untracked and not ignored" for line in status.splitlines()
           if line.startswith("??") and "/" not in line[3:].rstrip("/")]
    own = (G, GM / "workshop" / "bench", GM / "workshop" / "vaults")      # not workshop/vendor: clones are not our code
    return out + [f"{rel(path)} is a cache folder among the code" for top in own for path in top.rglob("__pycache__")]


def text() -> list:
    """A git hook has unix line ends (a CR breaks a sh hook), no code file starts with a byte-order mark, and the JSON parses."""
    out = [f".githooks/{p.name} has Windows line ends" for p in sorted((GM / ".githooks").glob("*")) if p.is_file() and b"\r\n" in p.read_bytes()]
    out += [f"{rel(path)} starts with a byte-order mark" for path in CODE if path.read_bytes().startswith(b"\xef\xbb\xbf")]
    for name in (".claude/settings.json", ".mcp.json", "workshop/vaults/pieces/pieces.canvas"):
        try:
            json.loads(read(name) or "{}")
        except ValueError:
            out.append(f"{name} is not valid JSON")
    return out


def backup() -> list:
    """GithubMaster has a remote. Without one every commit exists only on this disk. Adding one is Max's to do."""
    return [] if git(*ASKED[2]).strip() else ["there is no remote, so every commit exists only on this disk"]


CHECKS = [compiles, loads, docstring, shape, stdlib, in_place, worktree, wired, one_name, protects, no_cache, one_limit,
          stacks, order, copies, map_, proof, incidents, kinds, readme, guards, checklist, root, text, backup]


def faults() -> list[str]:
    out = []
    ask()
    for check in CHECKS:
        try:
            out += [f"{check.__name__.strip('_').replace('_', ' '):11} {line}" for line in check()]
        except Exception as error:          # a check that cannot run is itself a fault, never a silent pass
            out.append(f"{check.__name__.strip('_'):11} COULD NOT RUN: {type(error).__name__}: {error}")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    found = faults()
    print("".join(line + "\n" for line in found) + f"{len(CHECKS)} checks, {len(found)} faults")
    sys.exit(1 if found else 0)
