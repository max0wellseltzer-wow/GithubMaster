"""checkupGHM, GithubMaster's own checkup: 34 ways the doctor examines its parts and its whole. It changes nothing.

    python loadout/doctorGHM.py <GithubMaster>      runs these after the workspace checks
    python workshop/bench/checkupGHM.py                    only these; exit 1 if any fault
    python workshop/bench/checkupGHM.py --selftest         plants each fault of benched, preset, stack table,
                                                           blind and the log skip in a temp copy, and finds it

The bench proves pieces stack by installing them (minutes). This reads the repo as it stands (about two
seconds), so it can run at every session start. Each check is one function that returns its fault lines.
  Parts   compiles, loads, docstring, shape, stdlib, in place, worktree, wired, one name, protects, no cache, one limit, blind
  Whole   stacks, order, copies, map, proof, benched, preset, incidents, kinds, stack table, readme, guards, checklist,
          root, text, backup
  Words   paths, retired, tables, generated: what is written about the pieces is still true
  Law     constitution: every article of CONSTITUTION.md is still held by the code it names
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
KINDS = ("starts", "guards", "checks", "kits")
def fixture(path: Path) -> bool:
    """A file an eval plants in its sample project (`evals/<case>/files/...`): the eval's input, not this repo's
    code, so it is held to no rule here (Max: "ALLOW FIXTURES")."""
    parts = path.parts
    return any(a == "evals" and b == "files" for a, b in zip(parts, parts[2:]))


CODE = [p for root in (G, GM / "workshop" / "bench", GM / "workshop" / "vaults") for p in sorted(root.rglob("*.py"))
        if "skeleton" not in p.parts and not fixture(p)]   # fixture: a skill eval's sample project (evals/<case>/files/), not GHM code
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
TREES: dict = {}                   # each code file is parsed once, however many checks read it
ASKED = (("rev-parse", "--git-path", "hooks"), ("status", "--porcelain"), ("remote",),
         ("log", "--diff-filter=RD", "--name-status", "--format=", "-M"))      # every name git saw renamed or deleted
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


def read(name: str, at: Path = GM) -> str:
    path = at / name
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
    """A piece is <kind>/<thing>/<thing>.<variant>/, and a kit sits one folder deeper, in its group:
    kits/<group>/<thing>/<thing>.<variant>/ (the groups: README, "The kit groups")."""
    return [f"{rel(piece)} is not named {piece.parent.name}.<variant>" for piece in PIECES
            if not piece.name.startswith(piece.parent.name + ".")] + \
           [f"{rel(piece)} is a kit outside a group: move its folder into loadout/kits/<group>/ (README, The kit groups)"
            for piece in PIECES if piece.parents[1] == G / "kits" and (piece / "install.py").is_file()]


def stdlib() -> list:
    """A hook runs as `python -S`, without installed packages: it may import only the standard library and its neighbours."""
    ours = {p.stem for p in CODE} | {"session_guard"}       # guard.py under the name it is installed as
    ours |= {"focus"}       # written beside the recall hooks by recall.focus/install.py from longrun's page: stdlib only (tiktoken is tried, not needed)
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
    "read_ledger.py": "keeps one file a session, named by its session_id, under the main checkout's .claude/ledger/: it judges no checkout",
    "stop_decider.py": "keeps one flag a session, named by its session_id, under the main checkout's .claude/ledger/: it judges no checkout",
    "subagent_start.py": "runs the main checkout's SessionStart hooks and hands each the event, so each turns for itself",
    "skills_start.py": "prints the repo's list of skills, which is the owner's and the same in every checkout",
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
    return [f"{piece} is on disk and not in PIECES.md: run python workshop/bench/benchGHM.py --map" for piece in sorted(have - listed)] + \
           [f"{piece} is in PIECES.md and not on disk: run python workshop/bench/benchGHM.py --map" for piece in sorted(listed - have)]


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
    typed = [line.split("|", 4)[3].strip() for line in cases]           # the `typed` column of incidents.txt
    replayed = [row.split("|")[6].strip().strip("`") for row in rows]   # ...and of INCIDENTS.md, backticked
    return ([f"{len(cases)} incidents are written down and {len(rows)} were replayed: run the bench with --incidents"]
            if len(cases) != len(rows) else []) + \
           [f"incident `{text}` is written down and not replayed as typed: run the bench with --incidents"
            for text in dict.fromkeys(typed) if typed.count(text) > replayed.count(text)] + \
           [f"an incident is open: {row[:90]}" for row in rows if "OPEN" in row]


def kinds() -> list:
    """README's table of kinds names exactly the folders of loadout/, each once."""
    rows = re.findall(r"^\| `(\w+)/` \|", read("README.md"), re.M)
    named = set(rows)
    have = {p.name for p in G.iterdir() if p.is_dir()}
    return [f"loadout/{name}/ is not in README's kinds" for name in sorted(have - named)] + \
           [f"README's kinds has {rows.count(name)} rows for {name}/" for name in sorted(named) if rows.count(name) > 1] + \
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


def logged(at: Path = GM) -> set:
    """Every arm the bench's result logs hold a row for: `arm` of a usage.txt row, `| arm X` of an exams.txt line."""
    arms = set()
    for line in read(LOGS[0], at).splitlines():
        if line.startswith("{"):
            try:
                arms.add(json.loads(line).get("arm"))
            except ValueError:
                pass
    return (arms | set(re.findall(r"\| arm (\S+)", read(LOGS[1], at)))) - {None}


def recipes(at: Path = GM) -> dict:
    """Every preset file under loadout/presets/ and its subfolders (use/, experiments/<family>/), by its name."""
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted((at / "loadout/presets").rglob("*.json"))}


def finder():
    """settings_merge, whose find_piece is how presetGHM and the bench turn a preset's piece name into the folder it installs."""
    if str(G) not in sys.path:
        sys.path.insert(0, str(G))
    import settings_merge
    return settings_merge


def benched(at: Path = GM) -> list:
    """Every piece in PIECES.md and every preset has a bench receipt. A piece the map says is 'not benched yet', or a
    preset no row of usage.txt or exams.txt ran as its arm, is claimed and not measured: it is a warning (WARN_ONLY), printed every run, until the
    bench runs it. One line for the pieces and one for the presets, so a session start is not buried under them."""
    rows = re.findall(r"^\| `([^`]+)` \|.*not benched yet", read("workshop/maps/PIECES.md", at), re.M)
    arms = logged(at)
    bare = [name for name in recipes(at) if name not in arms]
    return ([f"{len(rows)} pieces in PIECES.md are not benched yet: " + ", ".join(row.rsplit("/", 1)[-1] for row in rows)]
            if rows else []) + ([f"{len(bare)} presets have no row in usage.txt or exams.txt: " + ", ".join(bare)] if bare else [])


def stack_table(at: Path = GM) -> list:
    """README's table of stacks names every stack file of loadout/stacks/, each once, and no stack that is not a file."""
    lines = read("README.md", at).splitlines()
    head = next((n for n, line in enumerate(lines) if re.match(r"\|\s*Stack\s*\|", line)), None)
    if head is None:
        return ["README has no table of stacks (a `| Stack |` header)"]
    rows = []
    for line in lines[head + 2:]:
        if not line.startswith("|"):
            break
        rows += re.findall(r"^\| `([\w.+-]+)` \|", line)
    have = {path.stem for path in (at / "loadout/stacks").glob("*.txt")}
    return [f"stack {name} is a file in loadout/stacks/ and not in README's table of stacks" for name in sorted(have - set(rows))] + \
           [f"README's table of stacks names {name}, which is no stack file" for name in sorted(set(rows) - have)] + \
           [f"README's table of stacks has {rows.count(name)} rows for {name}" for name in sorted(set(rows)) if rows.count(name) > 1]


def preset(at: Path = GM) -> list:
    """Every preset holds up as written. The static half of presetGHM's selftest (steps within the 1,200 bytes shown at
    start, its file name is its `name`, its keys, its `outside` entries, every piece found once); a preset that says it
    is '<preset> plus ...' (or '<preset> (a note) plus ...') holds every piece, limit and setting of that preset; and a preset with `judged` names there
    every lever it holds by judgment and not by a bench row (presets in use/ only: an experiment arm is a record) (no arm '<any>~<lever>' ran, and the preset it is 'plus'
    has no row of its own to carry it; '<preset> (as it was when this preset was made) plus' is an older copy: its
    levers shared with <preset> are carried, what it lacks is no fault). Presets that share one gap, as copies of one preset do, share one line."""
    merge = finder()                                     # the real finder, pointed at the loadout under `at`
    out, every, arms, unnamed = [], recipes(at), logged(at), {}
    live = {path.stem for path in (at / "loadout/presets/use").glob("*.json")}    # Max, 2026-11-30: "Apply all defaults" (decision 13: C)
    levers = lambda one: {piece.split()[0] for piece in one.get("pieces", [])} | set(one.get("env", {})) | set(one.get("settings", {}))  # noqa: E731
    for name, one in every.items():
        size = len("\n".join(one.get("workflow", [])).encode())
        out += [f"{name}: its steps are {size} bytes, over the 1,200 shown at start"] * (size > 1200)
        out += [f"{name}: the file's name and its `name` differ"] * (one.get("name") != name)
        out += [f"{name}: `{key}` is missing" for key in ("for", "pieces", "env", "workflow", "leaves_out") if key not in one]
        out += [f"{name}: an `outside` entry is not plugin:/hand: with a how" for need in one.get("outside", [])
                if need.get("needs", "").split(":")[0] not in ("plugin", "hand") or not need.get("how")]
        for piece in one.get("pieces", []):
            try:
                merge.find_piece(piece.split()[0], at / "loadout")
            except LookupError as why:
                out.append(f"{name}: {why}")
        claims = re.findall(r"(?<![\w.-])([\w.-]+)( \([^()]*\))? plus\b", one.get("for", ""))   # "X plus", "X (a note) plus"
        claim, note = next(((word, note) for word, note in claims if word in every), (None, ""))
        base = every.get(claim) if claim else None
        if base is not None and "as it was when" not in note:    # an older copy of X need not hold what X holds now
            lacks = sorted(levers(base) - levers(one))
            out += [f"{name} says it is {claim} plus more, and lacks {claim}'s " + ", ".join(lacks)] * bool(lacks)
        if "judged" in one and name in live:            # an experiment arm is a record of what ran, not a preset in use
            carried = levers(base) if base is not None and claim in arms else set()
            said = " ".join(one["judged"])
            loose = sorted(lever for lever in levers(one) - carried if not any(arm.endswith("~" + lever) for arm in arms)
                           and not re.search(r"(?<![\w.])" + re.escape(lever) + r"(?![\w.])", said))
            if loose:                                    # presets copied from one share its gaps: one line for them all
                unnamed.setdefault(tuple(loose), []).append(name)
    for loose, names in unnamed.items():
        who = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
        out.append(f"{who}: levers held by judgment and not named in `judged`: " + ", ".join(loose))
    return out


def blind(at: Path = GM) -> list:
    """No exam sitter (a bench function named exam*) passes --no-session-persistence while a preset holds a piece whose
    hook reads transcript_path: without a saved session that path names no file, so the piece sits every exam blind
    (all 83 rows before 2026-11-24: the packet said 'task: (none found)')."""
    sitters = []
    for path in sorted((at / "workshop/bench").glob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8", errors="replace")).body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("exam") and any(
                    isinstance(inner, ast.Constant) and inner.value == "--no-session-persistence" for inner in ast.walk(node)):
                sitters.append(f"workshop/bench/{path.name} {node.name}")
    merge = finder()                                     # the folder a preset's piece installs from, `+option` and all
    folders = set()
    for piece in {piece.split()[0] for one in recipes(at).values() for piece in one.get("pieces", [])}:
        try:
            folders.add(merge.find_piece(piece, at / "loadout"))
        except LookupError:
            pass                                         # preset() names a piece that is not there
    readers = sorted(folder.name for folder in folders if any(
        "transcript_path" in hook.read_text(encoding="utf-8", errors="replace") for hook in folder.glob("*.py") if hook.name != "install.py"))
    return [f"{sitter} passes --no-session-persistence, so {', '.join(readers)} sit its exams blind: the transcript_path "
            "they read is not there" for sitter in sitters] if readers else []


# ---- The words. The checks above prove the pieces work; these prove what is written about them is still true.
# What they read: every page a newcomer is sent to, and every docstring. Not the archive (history), not
# practices (Max's words, quoted as said), not insight notes (other people's words), not the handoff vault
# (what a session saw then), not a research run (it names pieces it proposes, which do not exist yet).
HERE = ("loadout", "workshop", ".githooks", "bench", "maps", "vaults", "presets", *KINDS, "stacks", "practices")
ELSEWHERE = ("docs/", "src/", "tests/", "tools/", "config/", "memory/", "dash/", "data/", "scratch/", "graphify-out/",
             ".claude/", ".obsidian/", ".git/", "~", "http")       # a path in a workspace, or outside this PC's GithubMaster
WORDS: dict = {}
LOGS = ("workshop/bench/usage.txt", "workshop/bench/exams.txt")   # append-only result logs: rows of what ran, not pages


def pages() -> dict:
    """Every text a reader is sent to, by its repo path: the markdown and stack files, and each code file's docstrings.
    Not the bench's result logs (LOGS): a row names the folder it ran in then, which may be gone since."""
    if not WORDS:
        roots = (G, GM / "workshop" / "bench", GM / "workshop" / "maps", GM / "workshop" / "vaults")
        skip = {"archived", "insights", "demo", "practices", "perm handoffs", "research"}
        docs = [GM / "README.md"] + sorted(p for root in roots for kind in ("*.md", "*.txt") for p in root.rglob(kind)
                                           if not skip & set(p.parts) and rel(p) not in LOGS)
        WORDS.update({rel(p): p.read_text(encoding="utf-8", errors="replace") for p in docs if p.is_file()})
        for path in CODE:
            said = [ast.get_docstring(node, clean=False) or "" for node in ast.walk(tree(path))
                    if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
            WORDS[rel(path)] = "\n".join(said)
    return WORDS


def named(text: str) -> set:
    """The words of a text that are written as a path in GithubMaster: in backticks or after C:/GithubMaster/."""
    quoted = [word for span in re.findall(r"`([^`\n]+)`", text) if not re.search(r"C:/(?!GithubMaster/)", span)
              for word in span.split()]                # a span holding another folder's path is that folder's business
    found = {word.rstrip(".,;:)") for word in quoted + re.findall(r"C:/GithubMaster/[\w.+/-]+", text)
             if "/" in word and not re.search(r"[<>*{}$|=\\]|PROJ|^C:/(?!GithubMaster/)", word)}
    return {(word.removeprefix("C:/GithubMaster/"), word.startswith("C:/GithubMaster/")) for word in found}


def spaced(word: str, text: str) -> list:
    """The backtick spans of a text that go on past `word` after a space: `workshop/vaults/perm handoffs/` is one
    folder, and named() splits it at the space. paths() takes the word as there when one of these is there."""
    return [span.rstrip(".,;:)") for span in re.findall(r"`([^`\n]+)`", text) if span.startswith(word + " ")]


def paths() -> list:
    """A page or docstring names a file or folder of GithubMaster that is not there: a rename or a move nobody followed."""
    out = []
    # the git folder every checkout shares: GM/.git in the main one; in a worktree .git is a file, the folder is the main one's
    run = subprocess.run(["git", "-C", str(GM), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    common = Path(run.stdout.strip()) if not run.returncode else GM / ".git"
    common = common if common.is_absolute() else GM / common
    for page, text in pages().items():
        for word, rooted in sorted(named(text)):
            if not rooted and (word.startswith(ELSEWHERE) or word.split("/")[0] not in HERE):   # only a path written as here
                continue
            if word.startswith(".claude/worktrees/"):     # a session's worktree is removed when its work is merged: a log names one that was
                continue
            if word.startswith(".git/"):                  # in a worktree .git is a file: .git/hooks/ is in the common git folder
                if (common / word.removeprefix(".git/")).exists():
                    continue
            bases = (GM, G, GM / "workshop", (GM / page).parent)
            if not any((base / path).exists() for base in bases for path in [word] + spaced(word, text)):
                out.append(f"{page} names {word}, which is not there")
    return out


def retired() -> list:
    """A name git has seen renamed or deleted, that nothing in the tree or the code still carries, is written in
    backticks on a page. Backticks say "this exists, use it"; history is told in plain words."""
    gone = {part for line in git(*ASKED[3]).splitlines() if "\t" in line for part in line.split("\t")[1].split("/")}
    live = set()
    for _, folders, names in os.walk(GM):
        folders[:] = [name for name in folders if name not in (".git", "graphify-out", "worktrees", "__pycache__")]
        live.update(folders, names)
    code = []                               # what the code itself still writes (a hook's installed name), docstrings aside
    for path in CODE:
        lines = TEXT[path].splitlines()
        for node in ast.walk(tree(path)):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) \
                    and ast.get_docstring(node, clean=False) is not None:
                lines[node.body[0].lineno - 1:node.body[0].end_lineno] = [""] * (node.body[0].end_lineno - node.body[0].lineno + 1)
        code += lines
    code = "\n".join(code)
    dead = {name for name in gone - live if len(name) > 4 and re.search(r"[._-]", name) and name not in code}
    return [f"{page} writes `{span}`: {name} was renamed or removed"
            for page, text in pages().items() for span in sorted(set(re.findall(r"`([^`\n]+)`", text)))
            for name in sorted(dead & set(re.split(r"[/\s]", span)))]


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


def generated() -> list:
    """A page that says "Generated by `X`" names a generator that is there."""
    return [f"{page} says it is generated by {tool.split()[0]}, which is not there"
            for page, text in pages().items() for tool in re.findall(r"Generated by `([^`]+)`", text)
            if tool.split()[0].endswith(".py") and not (GM / tool.split()[0]).is_file()]


STRENGTHS = ("refused", "built", "checked", "told", "promised")       # strongest first: CONSTITUTION.md, "How an article is held"


def articles(text: str) -> list[tuple[str, list[tuple[str, str, str]]]]:
    """CONSTITUTION.md's articles: [(heading, [(strength, file, name)])]; a promise has no file or name."""
    out = []
    for line in text.splitlines():
        if re.match(r"### \d+\. ", line):
            out.append((line[4:], []))
        elif out and (held := re.match(rf"- ({'|'.join(STRENGTHS)})\b(?: `([^`]+)` `([^`]+)`)?", line)):
            out[-1][1].append((held[1], held[2] or "", held[3] or ""))
    return out


def defines(path: Path, name: str) -> bool:
    """A Python file defines the name (a function, class or assignment at any depth); any other file holds the words."""
    if path.suffix != ".py":
        return name in path.read_text(encoding="utf-8", errors="replace")
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8", errors="replace"))):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return True
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return True
    return False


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


def constitution_selftest() -> bool:
    """A held article passes; a holder deleted, a name renamed, an unheld article and a false tally are each a fault."""
    good = ("### 0. Held.\n- checked `workshop/bench/checkupGHM.py` `constitution`: x\n- promised: y\n"
            "Tally: 1 articles. 0 refused, 0 built, 1 checked, 0 told, 0 promised. 1 promises inside held articles.\n")
    return (constitution(good) == []
            and "is not there" in " ".join(constitution(good.replace("checkupGHM.py", "gone.py")))
            and "no longer defines" in " ".join(constitution(good.replace("`constitution`", "`renamed`")))
            and "names no holder" in " ".join(constitution(good + "### 1. Unheld.\n"))
            and "tally is not true" in " ".join(constitution(good.replace("1 checked", "1 refused"))))


def session_root(texts: dict | None = None) -> list:
    """A hook that takes its repo from CLAUDE_PROJECT_DIR (to run as a plugin) keeps a copy installed in
    <repo>/.claude/hooks/ on that repo (_COPY). Without it, a repo seeded or set up from a GithubMaster session guarded
    GithubMaster instead (rule_guard and four more, merged from master 2026-12-04)."""
    texts = TEXT if texts is None else texts
    return [f"{rel(path) if isinstance(path, Path) else path} follows CLAUDE_PROJECT_DIR without the _COPY guard"
            for path, text in texts.items()
            if '_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")' in text and "not _COPY" not in text]


def memory_sheet() -> list:
    """The committed memory exam sheet is there and its plant questions fill (memory_plant.sheet_faults). It lives
    here, not in memory_plant's selftest, because an exam's copy hides the vaults and grades every selftest."""
    bench = str(GM / "workshop" / "bench")
    if bench not in sys.path:
        sys.path.insert(0, bench)
    import memory_plant
    return memory_plant.sheet_faults()


CHECKS = [compiles, loads, docstring, shape, stdlib, in_place, worktree, wired, one_name, protects, no_cache, one_limit,
          blind, stacks, order, copies, map_, proof, benched, preset, incidents, kinds, stack_table, readme, guards,
          checklist, root, text, backup, paths, retired, tables, generated, constitution, memory_sheet,
          session_root]


WARN_ONLY = {"benched"}    # Max, 2026-12-02 ("un bench the check"): printed every checkup run, never a fault; only paid bench runs clear it.
                           # doctorGHM counts every line it gets as a fault and tells each session start, so it takes faults() only.


def faults(warnings: bool = False) -> list[str]:
    """The checks' lines: the faults, or with `warnings` the lines of the WARN_ONLY checks, which do not fail the run."""
    out = []
    ask()
    for check in CHECKS:
        if (check.__name__ in WARN_ONLY) != warnings:
            continue
        try:
            out += [f"{check.__name__.strip('_').replace('_', ' '):11} {line}" for line in check()]
        except Exception as error:          # a check that cannot run is itself a fault, never a silent pass
            out.append(f"{check.__name__.strip('_'):11} COULD NOT RUN: {type(error).__name__}: {error}")
    return out


def replay_selftest() -> bool:
    """An edited incident with the same count is caught, and the real files pass."""
    global read
    real = read
    lines = real("workshop/bench/incidents.txt").splitlines()
    i = next(n for n, line in enumerate(lines) if line.strip() and line[0] != "#")
    edited = "\n".join(lines[:i] + [lines[i].replace("git commit -m probe", "git status")] + lines[i + 1:]) + "\n"
    try:
        read = lambda name: edited if name.endswith("incidents.txt") else real(name)
        stale = incidents()
    finally:
        read = real
    return bool(stale) and not any("not replayed" in line for line in incidents())


def selftest() -> int:
    """Plant each fault of the new checks in a temp copy and see it found; then mend it and see it gone."""
    import shutil
    import tempfile
    at, bad = Path(tempfile.mkdtemp()), []
    try:
        put = lambda name, body: ((at / name).parent.mkdir(parents=True, exist_ok=True), (at / name).write_text(body, encoding="utf-8"))  # noqa: E731
        for piece, hook in (("kits/g/x/x.a", "told.get('transcript_path')\n"), ("kits/g/y/y.b", "pass\n")):
            put(f"loadout/{piece}/install.py", "pass\n")
            put(f"loadout/{piece}/{piece[-3]}_hook.py", hook)
        put("workshop/maps/PIECES.md", "| `kits/g/x/x.a` | does | not benched yet: run the full bench |  |\n| `kits/g/y/y.b` | does | ok |  |\n")
        put("workshop/bench/usage.txt", '{"arm": "good~y.b"}\n{"arm": "arm"}\nnot a row\n')
        put("workshop/bench/exams.txt", "2026 | here | haiku | 1/1 right | arm good\n")
        one = lambda name, pieces, **more: json.dumps({"name": name, "for": more.pop("said", "x"), "pieces": pieces, "env": {},  # noqa: E731
                                                       "workflow": ["STEP"], "leaves_out": "-", **more})
        put("loadout/presets/use/good.json", one("good", ["x.a"]))     # presets sit in subfolders too
        put("loadout/presets/use/wide.json", one("wide", ["y.b"], said="good plus y", judged={"y.b": "why"}, settings={"lever": 1}))
        put("loadout/presets/experiments/fam/arm.json", one("arm", ["y.b"], judged={}, settings={"lever": 1}))   # a record: not held to `judged`
        put("loadout/stacks/lean.txt", "x.a\n")
        put("loadout/stacks/wide.txt", "y.b\n")
        put("README.md", "| Stack | Pick it when |\n|---|---|\n| `lean` | a |\n| `lean` | b |\n\nafter\n")
        put("workshop/bench/sit.py", 'def exam_ask():\n    return ["claude", "--no-session-persistence"]\n')
        planted = {"benched": (benched, ["1 pieces in PIECES.md are not benched yet: x.a", "1 presets have no row"]),
                   "preset": (preset, ["wide says it is good plus more, and lacks good's x.a", "wide: levers held by judgment and not named in `judged`: lever"]),
                   "stack table": (stack_table, ["stack wide is a file", "2 rows for lean"]),
                   "blind": (blind, ["workshop/bench/sit.py exam_ask passes --no-session-persistence, so x.a sit"])}
        for name, (check, wanted) in planted.items():
            found = check(at)
            bad += [f"{name} did not find a planted fault: {want!r} in {found}" for want in wanted if not any(want in line for line in found)]
        put("workshop/maps/PIECES.md", "| `kits/g/x/x.a` | does | ok |  |\n")
        put("workshop/bench/usage.txt", '{"arm": "good"}\n{"arm": "good~y.b"}\n{"arm": "wide"}\n{"arm": "arm"}\n{"arm": "old"}\n{"arm": "older"}\n')
        put("loadout/presets/use/wide.json", one("wide", ["x.a", "y.b"], said="good plus y", judged={"y.b": "why", "lever": "why"}, settings={"lever": 1}))
        frozen = "good (as it was when this preset was made) "    # an older copy of good: its levers carried, what it lacks no fault ("X with" is a variant, not a claim)
        put("loadout/presets/use/old.json", one("old", ["x.a", "y.b"], said=frozen + "plus y", judged={"y.b": "why"}))
        put("loadout/presets/use/older.json", one("older", ["y.b"], said=frozen + "plus y", judged={"y.b": "why"}))
        put("README.md", "| Stack | Pick it when |\n|---|---|\n| `lean` | a |\n| `wide` | b |\n")
        put("workshop/bench/sit.py", 'def exam_ask():\n    return ["claude"]\n')
        for name, (check, _) in planted.items():
            bad += [f"{name} still faults a mended copy: {line}" for line in check(at)]
        bad += [f"pages() reads the result log {name} as a page" for name in LOGS if name in pages()]
        bad += ["spaced() does not join a folder whose name has a space"] * (
            spaced("workshop/vaults/perm", "see `workshop/vaults/perm handoffs/`.") != ["workshop/vaults/perm handoffs/"]
            or spaced("loadout/x.py", "`loadout/x.py`") != [])
        bad += ["fixture() does not tell an eval's planted file from the eval's own code"] * (
            not fixture(Path("skills/x/evals/one/files/src/app.py")) or fixture(Path("skills/x/evals/one/check.py"))
            or fixture(Path("files/evals/app.py")))
        bad += ["an edited incident with the same count was not caught, or a real one not replayed"] * (not replay_selftest())
        hooked = '_SESSION = os.environ.get("CLAUDE_PROJECT_DIR")\n'
        bad += ["a hook following CLAUDE_PROJECT_DIR without _COPY was not caught"] * (
            not session_root({"x.py": hooked}) or bool(session_root({"x.py": hooked + "if _SESSION and not _COPY:"})))
    finally:
        shutil.rmtree(at, ignore_errors=True)
    print("".join(f"  {line}\n" for line in bad) + ("CHECKUP SELFTEST FAILED" if bad else "CHECKUP SELFTEST OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    found, warned = faults(), faults(warnings=True)
    print("".join(line + "\n" for line in found) + "".join(f"warning: {line}\n" for line in warned)
          + f"{len(CHECKS)} checks, {len(found)} faults, {len(warned)} warnings")
    sys.exit(1 if found else 0)
