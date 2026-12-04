"""Add to a repo's shared files without removing anything, so pieces stack in any order.

Every guard and kit writes the files other pieces also write through these four functions.
Each only appends what is missing, so a second install adds nothing and no piece can drop
another's entries.

    merge(repo, hooks, deny, ask)  .claude/settings.json: hook groups, deny and ask rules. A `Bash(...)` rule is
                                   written for PowerShell and for `git -C <folder>` too. A group that runs the
                                   same script with other python flags is replaced where it stands, so
                                   a newer installer run on an old workspace updates the hook and never
                                   doubles it. That re-run is the whole migrate step. Each hook it
                                   writes is given three times Claude Code's time limit (LIMIT).
    check(repo, commands)          config/checks.txt: commands that must pass before a session ends
                                   (checks/gate/gate.base runs them). The list is protected here: only
                                   an installer adds a line, and no session edits or removes one.
    unhook(repo, needle, matcher)  .claude/settings.json: a piece removes its own retired hook; with `matcher`,
                                   only the groups on exactly that matcher
    piece(path)                    another piece's install.py, imported by path
    kit(piece, repo, script, hooks) a small kit's whole install: its script and kits/hookkit.py copied to
                                   .claude/hooks/, then each event's matcher -> hook running the script
    find_piece(name)               a piece's folder by its name (`rtk.base`), at any depth under loadout/; the old
                                   path form (`kits/shrink/rtk/rtk.base`) a stack.txt records is read by its last part
    allow_new(repo, patterns)      config/allowed-new.txt: where a kit's files may go, which
                                   every layout guard reads, so a kit's files are never strays
    ignore(repo, lines)            .gitignore
    mcp_server(repo, name, spec)   .mcp.json: one server, others kept
    start_hook(repo, program)      SessionStart: one of GithubMaster's own tools, by a path that holds on any PC
    plugins(repo, switches)        .claude/settings.json: enabledPlugins, a switch already set is kept
    env(repo, values)              .claude/settings.json: env, a variable already set is kept
    setting(repo, values)          .claude/settings.json (or settings.local.json): top-level keys such as
                                   autoCompactWindow or agent, a key already set is kept unless replace=True
    owner()                        what this PC's owner is called, for every message and note a piece writes.
                                   merge() also writes it into the workspace's settings as GHM_OWNER, where
                                   the hooks read it: a hook is copied byte for byte and holds no name
    name_owner(name)               sets that name for this PC (applyGHM.py --owner)
    repo_arg(args, doc)            an install.py's first argument as its repo; no argument, a flag (`--help`)
                                   or a path that is no folder is refused with the piece's usage lines, and
                                   nothing is written. unmade_repo(script) is the selftest case for it

    python settings_merge.py --selftest
    python settings_merge.py --limits <repo>    every hook already in a hand-wired workspace gets the limit
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

SCHEMA = "https://json.schemastore.org/claude-code-settings.json"
CHECKS = "config/checks.txt"
PROTECTED = "config/do-not-edit.txt"
PYTHON_FLAGS = re.compile(r"^python(\s+-[A-Za-z]+)*\s+")
SCRIPT_FOLDER = re.compile(r'"?[^"\s]*[\\/]([\w.+-]+\.py)"?')      # "<any folder>/x.py" -> x.py
# A hook's `timeout`, in seconds. Claude Code gives a command hook 600, and 30 on UserPromptSubmit
# (code.claude.com/docs/en/hooks, read 2026-11-17). Every hook an installer writes gets three times that;
# a timeout already written on a hook is kept, unless it is one this file would have written itself (WRITTEN) and the
# hook's limit is now another: then it was never chosen by hand, and the true limit replaces it (a workspace given
# cache.handoff before its timer got LONGER kept 1800 on a 3000-second wait). Running an installer again stamps a
# workspace made before this.
LIMIT, LIMITS = 1800, {"UserPromptSubmit": 90}
# One hook is allowed longer: cache.handoff's idle timer waits 50 minutes before it may speak, so it gets an hour
# (Max, 2026-11-24: "THe rule gets a exception for that hook."). Keyed by a part of the hook's command.
LONGER = {'idle_handoff.py" --wait': 3600}


def limit(event: str, hook: dict) -> int:
    """The time limit a hook gets: its own where LONGER names its command, else its event's, else LIMIT."""
    return next((seconds for part, seconds in LONGER.items() if part in hook.get("command", "")), LIMITS.get(event, LIMIT))


def stamp(event: str, hook: dict, old: dict | None = None) -> None:
    """Give `hook` its time limit. The limit `old` (the same hook as it stands in the settings) carries is kept when
    someone chose it; one this file wrote itself (WRITTEN) that is no longer the hook's limit is replaced."""
    had = (old or {}).get("timeout", hook.get("timeout"))
    hook["timeout"] = limit(event, hook) if had is None or (had in WRITTEN and had != limit(event, hook)) else had


WRITTEN = {LIMIT, *LIMITS.values(), *LONGER.values()}


# What this PC's owner is called. One line in a file in the home folder, so it is the same for every clone and
# worktree of GithubMaster on the PC and is never committed with it. NOBODY is said where no name was given.
OWNER_FILE = Path.home() / ".claude" / "ghm-owner.txt"
NOBODY = "the owner"
NAME = re.compile(r"[^\W_][\w .-]{0,39}")      # it becomes a file name and a note header's value: no quote, no colon


def owner() -> str:
    """What this PC's owner is called: GHM_OWNER when the shell or the session sets it, else the line
    name_owner() wrote, else NOBODY. A name NAME does not allow is not used."""
    try:
        name = (os.environ.get("GHM_OWNER") or OWNER_FILE.read_text(encoding="utf-8")).strip()
    except OSError:
        name = ""
    return name if NAME.fullmatch(name) else NOBODY


def name_owner(name: str) -> str:
    """Set what this PC's owner is called. A workspace takes the name the next time a piece is installed in it."""
    name = name.strip()
    if not NAME.fullmatch(name):
        raise SystemExit(f"REFUSED: {name!r} cannot be the owner's name. It starts with a letter or a digit and holds "
                         "letters, digits, spaces, dots and hyphens, 40 at most: it becomes a file name and a note header.")
    OWNER_FILE.parent.mkdir(parents=True, exist_ok=True)
    OWNER_FILE.write_text(name + "\n", encoding="utf-8", newline="\n")
    return name


def save(target: Path, settings: dict) -> None:
    """Write the settings whole beside the file, then swap it in: a session starting meanwhile never reads
    half a file. A settings file is read as utf-8-sig, so one PowerShell saved with a mark still parses;
    one that does not parse raises here in the installer, and is never written over."""
    target.parent.mkdir(parents=True, exist_ok=True)
    whole = target.with_name(target.name + ".tmp")
    whole.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    os.replace(whole, target)


def script(group: dict) -> tuple:
    """What a hook group runs, without python's own flags or the folder the script is in: `python -B x.py --stop`,
    `python -S -B x.py --stop` and `python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py" --stop` are the same hook.
    No two hook files share a name (checkupGHM), so the name is the hook."""
    return (group.get("matcher"),
            tuple(SCRIPT_FOLDER.sub(r"\1", PYTHON_FLAGS.sub("python ", hook.get("command", "")))
                  for hook in group.get("hooks", [])))


def runs_where_it_lives(group: dict) -> bool:
    """A hook that runs its script where it lives in this repo, not from a copy in .claude/hooks/: GithubMaster
    runs its own pieces so (checkupGHM in_place). An install that would add the copy's hook beside it keeps this
    one, or the hook runs twice (lean-long applied to GithubMaster, 2026-11-24)."""
    commands = [hook.get("command", "") for hook in group.get("hooks", [])]
    return bool(commands) and all('"$CLAUDE_PROJECT_DIR/' in c and "/.claude/hooks/" not in c for c in commands)


def forms(rules: list) -> list:
    """Claude Code matches a rule against the command as typed. So each `Bash(...)` rule is written for both
    shells, and each git rule also as `git -C <folder> ...`. Any other rule is returned as it is."""
    out = []
    for rule in rules:
        typed = rule[5:-1] if rule.startswith("Bash(") else ""
        spelled = [typed] + ([typed.replace("git ", "git -C * ", 1)] if typed.startswith("git ") else [])
        out += [f"{shell}({form})" for form in spelled for shell in ("Bash", "PowerShell")] if typed else [rule]
    return out


def merge(repo: Path, hooks: dict | None = None, deny: list | None = None, ask: list | None = None) -> dict:
    """Append each hook group, deny rule and ask rule that is not already present, a shell rule in every
    form (forms). Returns the new settings."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    for kind, rules in (("deny", deny), ("ask", ask)):
        if rules:
            have = settings.setdefault("permissions", {}).setdefault(kind, [])
            have.extend(rule for rule in forms(rules) if rule not in have)
    for event, groups in (hooks or {}).items():
        have = settings.setdefault("hooks", {}).setdefault(event, [])
        for group in groups:
            # a copy: an installer may hand the same dict for two events, and each event has its own limit
            group = json.loads(json.dumps(group))
            same = [i for i, old in enumerate(have) if script(old) == script(group)]
            if same and runs_where_it_lives(have[same[0]]) and not runs_where_it_lives(group):
                continue                                      # it already runs where it lives: no copy beside it
            olds = have[same[0]].get("hooks", []) if same else []
            for at, hook in enumerate(group.get("hooks", [])):   # Max, 2026-11-17: three times the time a hook is allowed
                stamp(event, hook, olds[at] if at < len(olds) else None)
            if same:
                have[same[0]] = group
            else:
                have.append(group)
    if owner() != NOBODY:           # a hook says the owner's name, and reads it from the session's environment
        settings.setdefault("env", {})["GHM_OWNER"] = owner()
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, settings)
    return settings


def limits(repo: Path) -> int:
    """Give every hook already in the settings the time limit, as merge() does: a bare hook gets one, and one
    this file wrote that is no longer the hook's limit is put right. For a workspace wired by hand, whose hooks
    no installer writes (`python settings_merge.py --limits <repo>`). Returns how many hooks got one."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    bare = [(event, hook) for event, groups in settings.get("hooks", {}).items() for group in groups
            for hook in group.get("hooks", []) if hook.get("timeout") in (None, *WRITTEN) and hook.get("timeout") != limit(event, hook)]
    for event, hook in bare:
        stamp(event, hook)
    if bare:
        save(target, settings)
    return len(bare)


LOADOUT = Path(__file__).resolve().parent


def find_piece(name: str, root: Path = LOADOUT) -> Path:
    """`rtk.base` -> loadout/kits/<group>/rtk/rtk.base, found at any depth, so a piece can move to another folder.
    A path (`kits/shrink/rtk/rtk.base`, as old stacks and workspaces record it) is read by its last part.
    A name with a `+option` falls back to the piece without it. Names are unique: two hits are an error."""
    name = name.replace("\\", "/").rstrip("/").split("/")[-1]
    for want in dict.fromkeys([name, name.split("+")[0]]):
        for fresh in (False, True):         # a miss looks again before falling back, so a piece made since is found
            hits = sorted(folder for folder in pieces_under(root, fresh).get(os.path.normcase(want), [])
                          if (folder / "install.py").is_file())
            if len(hits) == 1:
                return hits[0]
            if len(hits) > 1:
                raise LookupError(f"{name}: {len(hits)} pieces carry that name: " + ", ".join(h.relative_to(root).as_posix() for h in hits))
    raise LookupError(f"{name}: no piece of that name under {root}")


_PIECES: dict = {}


def pieces_under(root: Path, fresh: bool = False) -> dict:
    """Every piece folder under `root` by its name (in the OS's case: Windows matches any case, as the walk per
    lookup did), from one walk kept for the process. A walk per lookup made presetGHM's selftest walk the tree
    2,793 times (39 s here, past CI's 300 s on Windows, 2026-12-02). A duplicate made after the walk is not seen
    until a miss walks again; every new process (each hook, each checkup) walks afresh and raises on it."""
    if fresh or str(root) not in _PIECES:
        found: dict = {}
        for path in root.rglob("install.py"):
            if "__pycache__" not in path.parts:
                found.setdefault(os.path.normcase(path.parent.name), []).append(path.parent)
        _PIECES[str(root)] = found
    return _PIECES[str(root)]


def piece(path: Path):
    """Import another piece's file by its path, so one installer can call another's install()."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(re.sub(r"\W", "_", path.parent.name + "_" + path.stem), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def start_hook(repo: Path, program: Path) -> str:
    """The SessionStart hook that runs one of GithubMaster's own tools (`<program> --start <workspace>`) on a
    workspace. The command names the tool where GithubMaster is kept on this PC; in GithubMaster's own settings
    it names it under $CLAUDE_PROJECT_DIR, so a clone on any PC or in the cloud runs it (the doctor's hook named
    C:/GithubMaster and ran nowhere else). A hook for the same tool at another path is rewritten where it
    stands, never moved: the order of a settings file is not changed. Returns the command."""
    repo, program = Path(repo).resolve(), Path(program).resolve()
    inside = program.is_relative_to(repo)
    place = "$CLAUDE_PROJECT_DIR/" + program.relative_to(repo).as_posix() if inside else program.as_posix()
    command = f'python -B "{place}" --start "$CLAUDE_PROJECT_DIR"'
    target = repo / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    tail, stale = f'/{program.name}" --start "$CLAUDE_PROJECT_DIR"', 0
    for group in settings.get("hooks", {}).get("SessionStart", []):
        for hook in group.get("hooks", []):
            if hook.get("command", "").endswith(tail) and hook["command"] != command:
                hook["command"], stale = command, stale + 1
    if stale:
        save(target, settings)
    merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]})
    return command


def place(piece: Path, repo: Path, *names: str) -> Path:
    """Copy a piece's files to <repo>/.claude/hooks/, where a workspace keeps its hooks and its tools. Refused
    before anything is written: a repo that is no folder (a mistyped path is not made), a file the piece lacks.
    A copy already there is replaced. Returns the first copy."""
    repo, missing = Path(repo).resolve(), [name for name in names if not (Path(piece) / name).is_file()]
    if not repo.is_dir() or missing:
        raise SystemExit(f"REFUSED: {repo} is not a folder." if not repo.is_dir() else
                         f"REFUSED: {piece} lacks {', '.join(missing)}. Nothing was written.")
    dest = repo / ".claude" / "hooks"
    dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copyfile(Path(piece) / name, dest / name)
    return dest / names[0]


def kit(piece: Path, repo: Path, script: str, hooks: dict, args: str = "") -> Path:
    """Install a kit built on kits/hookkit.py: copy its script and hookkit beside it, then wire `hooks`
    ({event: matcher or ""}) to run the script. Returns the copied script."""
    copied = place(piece, repo, script)
    place(LOADOUT / "kits", repo, "hookkit.py")
    line = f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{script}"' + (f" {args}" if args else "")
    merge(Path(repo).resolve(), {name: [{**({"matcher": match} if match else {}),
                                        "hooks": [{"type": "command", "command": line}]}]
                                 for name, match in hooks.items()})
    return copied


def unhook(repo: Path, needle: str, matcher: str | None = None) -> int:
    """Remove every hook group whose command mentions `needle`. For a piece retiring its OWN old hook
    when it is run on an older workspace; never for another piece's. Returns how many were removed.
    A piece whose hook kept its command and changed only its matcher names the old `matcher`: without it the
    hook it has now is removed too and added back at the end of the list, so a second install moves it."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    removed = 0
    for event, groups in list(settings.get("hooks", {}).items()):
        kept = [group for group in groups if (matcher is not None and group.get("matcher") != matcher)
                or not any(needle in hook.get("command", "") for hook in group.get("hooks", []))]
        removed += len(groups) - len(kept)
        if kept:
            settings["hooks"][event] = kept
        else:
            del settings["hooks"][event]
    if removed:
        save(target, settings)
    return removed


def append_lines(path: Path, lines: list, header: str = "") -> list:
    """Append each line not already in the file. Returns the lines added."""
    have = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    missing = [line for line in lines if line not in have]
    if missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        block = ([header] if header and header not in have else []) + missing
        lead = "\n" if have and have[-1] else ""
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(lead + "\n".join(block) + "\n")
    return missing


def name_in_readme(repo: Path, path: str, by: str = "") -> bool:
    """A folder's README lists what is in it: the house rule a session is told to rely on. So a piece that
    puts a file or folder somewhere says so in that folder's README, in one added line. Nothing is written
    when the folder has no README, the name is already in it, or the name starts with a dot."""
    folder = path.endswith(("/", "/*"))
    rel = Path(path[:-1] if path.endswith("*") else path)
    name = rel.name
    readme = Path(repo) / rel.parent / "README.md"
    if not name or name.startswith(".") or "*" in name or not readme.is_file():
        return False
    if re.search(r"`" + re.escape(name) + r"/?`", readme.read_text(encoding="utf-8", errors="replace")):
        return False
    append_lines(readme, [f"- `{name}{'/' if folder else ''}`: added by {by or 'a piece'}; "
                          "that piece's docstring in GithubMaster says what it is."])
    return True


def allow_new(repo: Path, patterns: list, by: str = "") -> list:
    for pattern in patterns:              # what a piece registers as its own, the folder's README names
        name_in_readme(repo, pattern, by)
    return append_lines(Path(repo) / "config" / "allowed-new.txt", patterns, "# added by " + by if by else "")


def check(repo: Path, commands: list, by: str = "") -> list:
    """Add commands to the check list, creating and protecting it. Returns the commands added."""
    repo = Path(repo)
    append_lines(repo / CHECKS, ["# One command per line, run from the repo root. Each must exit 0 before a session ends.",
                                 "# Only an installer adds a line. Sessions cannot edit this file."])
    append_lines(repo / PROTECTED, [CHECKS])
    merge(repo, deny=[f"Edit({CHECKS})", f"Write({CHECKS})"])
    name_in_readme(repo, CHECKS, by or "checks/gate/gate.base")
    return append_lines(repo / CHECKS, commands, "# added by " + by if by else "")


def ignore(repo: Path, lines: list, by: str = "") -> list:
    return append_lines(Path(repo) / ".gitignore", lines, "# added by " + by if by else "")


def mcp_server(repo: Path, name: str, spec: dict) -> None:
    target = Path(repo) / ".mcp.json"
    config = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    config.setdefault("mcpServers", {})[name] = spec
    save(target, config)                       # whole beside it, then swapped in, as every settings file


def plugins(repo: Path, switches: dict) -> dict:
    """Set enabledPlugins entries the repo's settings do not have yet. One already there is kept."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("enabledPlugins", {})
    for name, on in switches.items():
        have.setdefault(name, on)
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, settings)
    return have


def env(repo: Path, values: dict, replace: bool = False) -> dict:
    """Set environment variables for the workspace's sessions that its settings do not set yet.
    replace=True is for a variable the installer owns and must keep true (where GithubMaster is)."""
    target = Path(repo) / ".claude" / "settings.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    have = settings.setdefault("env", {})
    for name, value in values.items():
        have[name] = value if replace else have.get(name, value)
    target.parent.mkdir(parents=True, exist_ok=True)
    save(target, settings)
    return have


def setting(repo: Path, values: dict, replace: bool = False, local: bool = False) -> dict:
    """Set top-level settings keys (autoCompactWindow, agent, ...) that the workspace's settings do not set yet,
    in .claude/settings.json, or with local=True in .claude/settings.local.json (this clone's own, not in git).
    replace=True is for a key the installer owns and must keep true. Returns the whole settings written."""
    target = Path(repo) / ".claude" / ("settings.local.json" if local else "settings.json")
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    settings.setdefault("$schema", SCHEMA)
    for key, value in values.items():
        settings[key] = value if replace else settings.get(key, value)
    save(target, settings)
    return settings


LAYER = re.compile(r"[a-z]+")


def layer(repo: Path, role: str) -> dict | None:
    """A layer's file, `.claude/layers/<role>.json`: what its owner published, or None when there is none or it cannot be
    read. The layer contract (ticket 19): a role a stack fills at most once; only its owner writes the file, any piece
    may read it. A role name that is not plain lowercase letters is refused."""
    if not LAYER.fullmatch(role):
        raise ValueError(f"a layer is named by plain lowercase letters, not {role!r}")
    try:
        data = json.loads((Path(repo) / ".claude" / "layers" / f"{role}.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def repo_arg(args: list, doc: str | None) -> Path:
    """The repo an install.py was given: its first argument. Refused before anything is written: no argument, a
    flag (`--help` is not a folder to make) or a path that is no folder. The piece's own usage lines (the indented
    `python ...` lines of its docstring) are printed instead."""
    if args and not args[0].startswith("-") and Path(args[0]).is_dir():
        return Path(args[0])
    usage = [line.strip() for line in (doc or "").splitlines() if line.startswith("    python ")]
    raise SystemExit(f"REFUSED: {args[0] + ' is not a folder' if args else 'no repo was given'}. Nothing was written.\n"
                     "usage: " + "\n       ".join(usage))


def unmade_repo(script: Path) -> list:
    """For an install.py's selftest: what went wrong when it was run with no repo, with a flag and with a path that
    is no folder, each from an empty folder. A refused run exits 1, prints its usage and leaves no folder behind."""
    import subprocess
    import tempfile

    bad = []
    for args in ([], ["--help"], ["no/such"]):
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run([sys.executable, "-B", str(script), *args], cwd=empty, capture_output=True,
                                  encoding="utf-8", errors="replace")
            left, run = sorted(path.name for path in Path(empty).iterdir()), f"`install.py {' '.join(args)}`".replace(" `", "`")
            bad += [f"{run} was not refused (exit {done.returncode})"] * (done.returncode != 1 or "REFUSED" not in done.stderr)
            bad += [f"{run} printed no usage line"] * ("usage: python " not in done.stderr)
            bad += [f"{run} left {', '.join(left)} behind"] * bool(left)
    return bad


def selftest() -> int:
    import tempfile

    global OWNER_FILE
    problems = []
    os.environ.pop("GHM_OWNER", None)                  # this PC's own name stays out of the test
    with tempfile.TemporaryDirectory() as tmp:       # find_piece keeps one walk: what is made after it is still found
        kit = Path(tmp) / "kits"
        (kit / "a" / "x.base").mkdir(parents=True)
        (kit / "a" / "x.base" / "install.py").write_text("", encoding="utf-8")
        first = find_piece("x.base+opt", kit)        # no x.base+opt yet: the piece without the option
        (kit / "b" / "x.base+opt").mkdir(parents=True)
        (kit / "b" / "x.base+opt" / "install.py").write_text("", encoding="utf-8")
        (kit / "c" / "y.base").mkdir(parents=True)
        (kit / "c" / "y.base" / "install.py").write_text("", encoding="utf-8")
        if first.name != "x.base" or find_piece("x.base+opt", kit).name != "x.base+opt" or find_piece("y.base", kit).name != "y.base":
            problems.append("a piece made after find_piece's walk was not found, or its option fell back to the plain piece")
    with tempfile.TemporaryDirectory() as tmp:
        OWNER_FILE, repo = Path(tmp) / "home" / "owner.txt", Path(tmp) / "repo"
        nameless = merge(repo, deny=["Read(.env)"]).get("env")
        name_owner("Ada Lovelace")
        named = merge(repo, deny=["Read(.env)"]).get("env")
        if owner() != "Ada Lovelace" or nameless is not None or named != {"GHM_OWNER": "Ada Lovelace"}:
            problems.append(f"the owner's name was not kept, or not written where hooks read it: {nameless}, {named}")
        os.environ["GHM_OWNER"] = "Zed"
        if owner() != "Zed":
            problems.append("GHM_OWNER did not win over the name on file")
        os.environ["GHM_OWNER"] = 'a "quoted": name'
        try:
            name_owner('a "quoted": name')
            problems.append("a name a note header cannot hold was taken")
        except SystemExit:
            if owner() != NOBODY:
                problems.append("a name a note header cannot hold was used")
        os.environ.pop("GHM_OWNER")
        OWNER_FILE = Path(tmp) / "home" / "nobody.txt"      # no name for the cases below: they count every key
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        if layer(repo, "price") is not None:
            problems.append("a missing layer file was read as something")
        (repo / ".claude" / "layers").mkdir(parents=True)
        (repo / ".claude" / "layers" / "price.json").write_text('{"next_turn_usd_cold": 0.5}\n', encoding="utf-8")
        (repo / ".claude" / "layers" / "bad.json").write_text("not json", encoding="utf-8")
        (repo / ".claude" / "layers" / "list.json").write_text("[1, 2]", encoding="utf-8")
        if layer(repo, "price") != {"next_turn_usd_cold": 0.5}:
            problems.append("layer did not read a published layer file")
        if layer(repo, "bad") is not None or layer(repo, "list") is not None:
            problems.append("layer read a file that is not a JSON object as a layer")
        for name in ("../price", "Price", "price2", ""):
            try:
                layer(repo, name)
                problems.append(f"layer accepted the role name {name!r}")
            except ValueError:
                pass
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        plugins(repo, {"a@m": False, "b@m": False})
        merge(repo, deny=["Read(.env)"])
        if plugins(repo, {"a@m": True, "c@m": False}) != {"a@m": False, "b@m": False, "c@m": False}:
            problems.append("plugins changed a switch already set, or dropped one")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        (repo / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "env": {"X": "1"}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "a"}]}]}}), encoding="utf-8")
        b = {"hooks": [{"type": "command", "command": "b"}]}
        merge(repo, {"Stop": [b], "SessionStart": [b]}, ["Read(.env)", "Bash(rm -rf*)"])
        merge(repo, ask=["Bash(git commit*)"])
        out = merge(repo, {"Stop": [b]}, ["Bash(rm -rf*)"], ["Bash(git commit*)", "Bash(git push*)"])
        commit = ["Bash(git commit*)", "PowerShell(git commit*)", "Bash(git -C * commit*)", "PowerShell(git -C * commit*)"]
        if out["permissions"]["ask"] != commit + [rule.replace("commit", "push") for rule in commit]:
            problems.append("ask is not the union in order, in every form: " + str(out["permissions"]["ask"]))
        if out.get("model") != "opus" or out.get("env") != {"X": "1"}:
            problems.append("a key it was not given changed")
        if env(repo, {"X": "2", "Y": "3"}) != {"X": "1", "Y": "3"}:
            problems.append("env changed a variable already set, or did not add a new one")
        if out["permissions"]["allow"] != ["Bash(ls)"]:
            problems.append("permissions.allow changed")
        if out["permissions"]["deny"] != ["Read(.env)", "Bash(rm -rf*)", "PowerShell(rm -rf*)"]:
            problems.append("deny is not the union in order: " + str(out["permissions"]["deny"]))
        if [g["hooks"][0]["command"] for g in out["hooks"]["Stop"]] != ["a", "b"]:
            problems.append("an existing Stop hook was dropped, or a group was added twice")
        if [g["hooks"][0]["command"] for g in out["hooks"]["SessionStart"]] != ["b"]:
            problems.append("a new event was not added")
        if out["hooks"]["SessionStart"][0]["hooks"][0].get("timeout") != LIMIT or "timeout" in out["hooks"]["Stop"][0]["hooks"][0]:
            problems.append("a hook it wrote has no time limit, or one it did not write was given one")
        if "timeout" in b["hooks"][0]:
            problems.append("the installer's own hook dict was stamped in place")
        shared = {"hooks": [{"type": "command", "command": "python -B recipes.py"}]}   # memory.recipes: one dict, two events
        both = merge(repo, {"SessionStart": [shared], "UserPromptSubmit": [shared]})["hooks"]
        if (both["SessionStart"][-1]["hooks"][0]["timeout"], both["UserPromptSubmit"][-1]["hooks"][0]["timeout"]) != (LIMIT, 90):
            problems.append("one hook dict given for two events did not get each event's own limit")
        wait = lambda t: {"hooks": [{"type": "command", "command": 'python -S -B "x/idle_handoff.py" --wait', **t}]}  # noqa: E731
        merge(repo, {"Stop": [wait({"timeout": 1800})]})          # an old install: the limit before LONGER
        if merge(repo, {"Stop": [wait({})]})["hooks"]["Stop"][-1]["hooks"][0]["timeout"] != 3600:
            problems.append("a limit merge wrote itself, now too short, was kept on re-install")
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        settings["hooks"]["Stop"][-1]["hooks"][0]["timeout"] = 1234            # one chosen by hand
        save(repo / ".claude/settings.json", settings)
        if merge(repo, {"Stop": [wait({})]})["hooks"]["Stop"][-1]["hooks"][0]["timeout"] != 1234:
            problems.append("a limit chosen by hand was replaced")
        settings["hooks"]["Stop"][-1]["hooks"][0]["timeout"] = 1800
        settings["hooks"]["UserPromptSubmit"][-1]["hooks"][0]["timeout"] = 1800
        save(repo / ".claude/settings.json", settings)
        fixed = limits(repo)
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        if fixed != 3 or settings["hooks"]["Stop"][-1]["hooks"][0]["timeout"] != 3600 or \
                settings["hooks"]["UserPromptSubmit"][-1]["hooks"][0]["timeout"] != 90 or settings["hooks"]["Stop"][0]["hooks"][0].get("timeout") != LIMIT:
            problems.append(f"--limits did not put written limits right ({fixed} changed)")
        setting(repo, {"autoCompactWindow": 300000, "agent": "lead"})
        got = setting(repo, {"autoCompactWindow": 400000})
        if got.get("autoCompactWindow") != 300000 or got.get("agent") != "lead" or not got.get("hooks"):
            problems.append("setting changed a key already set, or lost another key")
        if setting(repo, {"agent": "x"}, replace=True).get("agent") != "x":
            problems.append("setting with replace=True did not replace")
        if setting(repo, {"idleCompaction": False}, local=True) != {"$schema": SCHEMA, "idleCompaction": False} \
                or "idleCompaction" in json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8")):
            problems.append("setting with local=True did not write settings.local.json alone")
        old, new = ({"matcher": "Bash", "hooks": [{"type": "command", "command": f"python {flags}x.py --stop"}]}
                    for flags in ("-B ", "-S -B "))
        merge(repo, {"PreToolUse": [old, b]})
        if [g["hooks"][0]["command"] for g in merge(repo, {"PreToolUse": [new]})["hooks"]["PreToolUse"]] != [new["hooks"][0]["command"], "b"]:
            problems.append("a hook given new python flags was doubled or moved")
        check(repo, ["python t.py"], "kit")
        check(repo, ["python t.py", "python u.py"], "kit")
        listed = [line for line in (repo / CHECKS).read_text(encoding="utf-8").splitlines() if line[:1] not in "#"]
        if listed != ["python t.py", "python u.py"] or CHECKS not in (repo / PROTECTED).read_text(encoding="utf-8"):
            problems.append("check did not add each command once, or left the list unprotected: " + str(listed))
        (repo / ".gitignore").write_text("x/\n", encoding="utf-8")
        ignore(repo, ["y/", "x/"], "kit")
        ignore(repo, ["y/"], "kit")
        if (repo / ".gitignore").read_text(encoding="utf-8").splitlines() != ["x/", "", "# added by kit", "y/"]:
            problems.append("ignore did not append once: " + repr((repo / ".gitignore").read_text()))
        allow_new(repo, [".obsidian/*"])
        allow_new(repo, [".obsidian/*"])
        if (repo / "config/allowed-new.txt").read_text(encoding="utf-8") != ".obsidian/*\n":
            problems.append("allow_new did not add exactly once")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "o"}}}), encoding="utf-8")
        mcp_server(repo, "graphify", {"command": "g"})
        servers = json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
        if set(servers) != {"other", "graphify"}:
            problems.append("mcp_server dropped another server")
        old, new, other = ({"matcher": m, "hooks": [{"type": "command", "command": c}]}
                           for m, c in (("Bash", "python x_y.py"), ("Bash|PowerShell", "python x_y.py"), ("Read", "python z.py")))
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"PostToolUse": [old, new, other]}}), encoding="utf-8")
        gone = unhook(repo, "x_y.py", "Bash")
        left = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
        if gone != 1 or left != [new, other]:
            problems.append("unhook with a matcher did not remove exactly the group on that matcher, in place")
        if unhook(repo, "x_y.py") != 1 or unhook(repo, "z.py") != 1 or json.loads(
                (repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]:
            problems.append("unhook without a matcher did not remove every group that names the script")
        live = {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/loadout/kits/k/k.base/k_hook.py" --go'}]}
        copy = {"hooks": [{"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/k_hook.py" --go'}]}
        old_place = {"hooks": [{"type": "command", "command": 'python -B "C:/GithubMaster/loadout/kits/k/k.base/k_hook.py" --go'}]}
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [live]}}), encoding="utf-8")
        merge(repo, {"SessionStart": [json.loads(json.dumps(copy))]})
        held = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        if [h["command"] for g in held for h in g["hooks"]] != [live["hooks"][0]["command"]]:
            problems.append("a hook that runs where it lives got its .claude/hooks copy beside it, or was replaced by it")
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [old_place]}}), encoding="utf-8")
        merge(repo, {"SessionStart": [json.loads(json.dumps(copy))]})
        held = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        if [h["command"] for g in held for h in g["hooks"]] != [copy["hooks"][0]["command"]]:
            problems.append("a hook at another PC's path was not replaced in place by the copy's hook")
        folder = repo / "x"
        folder.mkdir(parents=True)
        (folder / "README.md").write_text("- `data.py`: a file\n", encoding="utf-8")
        if not name_in_readme(repo, "x/a.py") or "- `a.py`" not in (folder / "README.md").read_text(encoding="utf-8"):
            problems.append("a name that is only a part of a listed name (a.py inside data.py) was taken as listed")
        if name_in_readme(repo, "x/data.py"):
            problems.append("a name already listed in backticks got a second line")
        doc, absent = "What it does.\n\n    python install.py <repo>\n    python install.py --selftest\n\nMore.\n", Path(tmp) / "no" / "such"
        if repo_arg([str(repo), "--help"], doc) != repo:
            problems.append("repo_arg did not return a repo that is a folder")
        for args in ([], ["--help"], ["--selftest", str(repo)], [str(absent)]):
            try:
                repo_arg(args, doc)
                problems.append(f"repo_arg took {args} as a repo")
            except SystemExit as stop:
                if not str(stop).startswith("REFUSED: ") or "usage: python install.py <repo>\n       python install.py --selftest" not in str(stop):
                    problems.append(f"repo_arg refused {args} without the usage lines: {stop}")
        if absent.parent.exists():
            problems.append("repo_arg made a folder for a path it refused")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SETTINGS MERGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    if "--limits" in sys.argv:
        at = sys.argv.index("--limits")
        if at + 1 >= len(sys.argv):
            print("usage: settings_merge.py --limits <repo>", file=sys.stderr)
            sys.exit(2)
        print(f"time limit given to {limits(Path(sys.argv[at + 1]))} hooks")
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
